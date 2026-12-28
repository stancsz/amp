"""Development-only shared completion review for the BFCL scaffold.

Each arm reviews its own proposed completion. No checker or gold is consulted
until offline replay. Review calls consume the same action budget.
"""
import argparse
import json
from pathlib import Path
import subprocess
import time
import uuid

import bfcl_harness as b


def packet(entry, docs, turn, history, phase):
    request = b.packet(entry, docs, turn, history)
    if phase == "review":
        instruction = (
            " Completion review. Independently check every explicit requirement of the current "
            "user request against the observed tool results. If an action is still needed, "
            "return the next calls to perform it. If the request is satisfied or cannot be "
            "fulfilled with the available information and tools, return {\"done\":true}. "
            "Do not assume a requested change succeeded without supporting results.")
    else:
        instruction = " Act on the current user request using the available tools."
    request["payload"]["task"] += instruction
    return request


def transition(phase, calls):
    if calls is None:
        return ("review", False) if phase == "act" else ("act", True)
    return "act", False


def decode_result(source, entry, docs, namespace):
    try:
        calls = b.decode(source, b.schemas(entry, docs)) if source else []
        result = b.execute(entry, calls, namespace) if calls else []
    except (ValueError, KeyError, TypeError):
        calls, result = [], ["Invalid action"]
    return calls, result


def run(args):
    entries, docs, manifest = b.checked_manifest(args.root)
    if not 7 <= args.start < args.stop <= len(manifest["dev"]):
        raise ValueError("only previously unused development indices 7 through 11")
    args.work.mkdir(parents=True, exist_ok=True)
    with args.trace.open("x", encoding="utf-8") as out:
        for ident in manifest["dev"][args.start:args.stop]:
            entry = entries[ident]
            for arm, (provider, model) in b.ARMS.items():
                directory = args.work / (ident + "-" + arm)
                directory.mkdir(exist_ok=False)
                namespace = "review_" + uuid.uuid4().hex
                history, step, failed = [], 0, False
                for turn in range(len(entry["question"])):
                    phase = "act"
                    for _ in range(b.MAX_TURN_STEPS):
                        if step >= b.MAX_STEPS:
                            failed = True
                            break
                        request = packet(entry, docs, turn, history, phase)
                        path = directory / f"request-{step}.json"
                        path.write_text(json.dumps(request), encoding="utf-8")
                        base = [str(args.amp.resolve()), "--request", str(path.resolve()), "--model", model,
                                "--effort", "high", "--prompt-tokens", "2304", "--timeout-ms", "120000"]
                        review = subprocess.run([base[0], "validate", *base[1:], "--review"],
                                                check=True, capture_output=True, text=True)
                        fingerprint = json.loads(review.stdout)["review_sha256"]
                        start = time.perf_counter()
                        proc = subprocess.run([base[0], "run", *base[1:], "--provider", provider,
                            "--review-sha256", fingerprint, "--once", str((directory / f"{step}.once").resolve()),
                            "--no-telemetry"], capture_output=True, text=True)
                        elapsed = round((time.perf_counter() - start) * 1000)
                        try:
                            response = json.loads(proc.stdout)
                        except ValueError:
                            response = {"status": "invalid_output"}
                        source = response.get("contribution", {}).get("text", "")
                        calls, result = decode_result(source, entry, docs, namespace)
                        row = {"id": ident, "arm": arm, "step": step, "turn": turn, "phase": phase,
                               "packet_sha256": b.digest(request), "source": source, "result": result,
                               "status": response.get("status"), "receipt": response.get("receipt"),
                               "elapsed_ms": elapsed, "exit_code": proc.returncode}
                        out.write(json.dumps(row) + "\n")
                        out.flush()
                        history.append({"turn": turn, "action": source, "result": result})
                        step += 1
                        if row["status"] != "completed":
                            failed = True
                            break
                        phase, finished = transition(phase, calls)
                        if finished:
                            break
                    else:
                        failed = True
                    if failed:
                        break
                print(ident, arm, step, "incomplete" if failed else "complete", flush=True)


def replay(root, trace):
    entries, docs, manifest = b.checked_manifest(root)
    ids = manifest["dev"][7:]
    groups = {}
    for line in trace.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        key = row["id"], row["arm"]
        if key[0] not in ids or key[1] not in b.ARMS:
            raise ValueError("unexpected development case")
        groups.setdefault(key, []).append(row)
    scores, metrics = {}, {}
    for (ident, arm), rows in groups.items():
        entry = entries[ident]
        namespace = "replay_review_" + uuid.uuid4().hex
        history, turns = [], [[] for _ in entry["question"]]
        phase, turn, turn_steps, failed = "act", 0, 0, False
        for step, row in enumerate(rows):
            if failed or turn >= len(turns) or step >= b.MAX_STEPS or row["step"] != step:
                raise ValueError("invalid ordering")
            if row["turn"] != turn or row["phase"] != phase:
                raise ValueError("phase mismatch")
            if row["packet_sha256"] != b.digest(packet(entry, docs, turn, history, phase)):
                raise ValueError("packet mismatch")
            receipt = row.get("receipt") or {}
            if receipt.get("dispatch_count") != 1 or receipt.get("synthetic") is not False:
                raise ValueError("invalid receipt")
            if row["status"] == "completed" and receipt.get("served_model") != b.ARMS[arm][1]:
                raise ValueError("model mismatch")
            calls, result = decode_result(row["source"], entry, docs, namespace)
            if result != row["result"]:
                raise ValueError("tool replay mismatch")
            if calls:
                turns[turn].append(calls)
            history.append({"turn": turn, "action": row["source"], "result": result})
            turn_steps += 1
            if row["status"] != "completed":
                failed = True
            phase, finished = transition(phase, calls)
            if finished:
                turn += 1
                turn_steps = 0
            elif turn_steps >= b.MAX_TURN_STEPS:
                failed = True
        complete = not failed and turn == len(turns)
        scores[ident, arm] = complete and b.score(root, entry, turns, namespace + "_score")
        metrics[ident, arm] = {"calls": len(rows), "reviews": sum(r["phase"] == "review" for r in rows),
                               "elapsed_ms": sum(r["elapsed_ms"] for r in rows)}
    return scores, metrics


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--trace", type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--amp", type=Path)
    p.add_argument("--work", type=Path)
    p.add_argument("--start", type=int, default=7)
    p.add_argument("--stop", type=int, default=12)
    args = p.parse_args()
    if args.execute:
        if not args.amp or not args.work:
            p.error("execution requires --amp and --work")
        run(args)
    else:
        scores, metrics = replay(args.root, args.trace)
        print(json.dumps({arm: {"cases": sum(a == arm for _, a in scores),
            "solved": sum(v for (_, a), v in scores.items() if a == arm),
            **{k: sum(v[k] for (_, a), v in metrics.items() if a == arm)
               for k in ("calls", "reviews", "elapsed_ms")}} for arm in b.ARMS}, indent=2))


if __name__ == "__main__":
    main()
