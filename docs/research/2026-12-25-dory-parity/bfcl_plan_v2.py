"""Development-only plan-and-execute scaffold with observed tool evidence."""
import argparse
import json
from pathlib import Path
import subprocess
import time
import uuid

import bfcl_harness as b


def observations(history):
    ledger = []
    for i, row in enumerate(history):
        if row["phase"] == "plan":
            continue
        try:
            action = json.loads(row["action"])
        except ValueError:
            action = row["action"]
        if action == {"done": True}:
            continue
        values = []
        for value in row["result"]:
            try:
                values.append(json.loads(value))
            except (ValueError, TypeError):
                values.append(value)
        ledger.append({"step": i, "turn": row["turn"], "action": action, "observed": values})
    return ledger


def packet(entry, docs, turn, history, phase, plan):
    if phase == "plan":
        instruction = (
            'Make a short plan for the current user request using only visible information. '
            'Return {"calls":[{"name":"make_plan","arguments":{"steps":["step"]}}]}. '
            'Describe the needed actions and conditions. Do not invoke tools in this phase.')
    else:
        instruction = (
            'Execute the request with the listed simulated functions. Return exactly one JSON '
            'object, {"calls":[{"name":"function_name","arguments":{}}]} or {"done":true}. '
            'Use the observed results to update your next action. The plan is provisional. '
            'Check conditions before acting and resolve errors from the observed results.')
    task = (instruction + " Functions: " + json.dumps(b.schemas(entry, docs), separators=(",", ":")) +
            " User turns so far: " + json.dumps(entry["question"][:turn + 1], separators=(",", ":")) +
            " Current plan: " + json.dumps(plan, separators=(",", ":")) +
            " Observed tool ledger: " + json.dumps(observations(history), separators=(",", ":")))
    return {"schema_version": 1, "operation": "prompt", "goal": "Complete the current tool task",
            "payload": {"task": task}}


def parse_plan(source):
    import re
    match = re.fullmatch(r"```(?:json)?\s*\n(.*?)\n```", source.strip(), re.S)
    obj = json.loads(match.group(1) if match else source)
    if set(obj) != {"calls"} or len(obj["calls"]) != 1:
        raise ValueError("invalid plan")
    call = obj["calls"][0]
    if set(call) != {"name", "arguments"} or call["name"] != "make_plan":
        raise ValueError("invalid plan")
    args = call["arguments"]
    if set(args) != {"steps"} or not isinstance(args["steps"], list) or not 1 <= len(args["steps"]) <= 8:
        raise ValueError("invalid plan")
    if any(not isinstance(s, str) or not 0 < len(s) <= 400 for s in args["steps"]):
        raise ValueError("invalid plan")
    return args["steps"]


def advance(phase, source, entry, docs, namespace):
    if phase == "plan":
        try:
            return parse_plan(source), [], "act", False
        except (ValueError, TypeError, KeyError):
            return [], ["Invalid plan"], "plan", False
    try:
        calls = b.decode(source, b.schemas(entry, docs)) if source else []
        result = b.execute(entry, calls, namespace) if calls else []
    except (ValueError, KeyError, TypeError):
        calls, result = [], ["Invalid action"]
    return None, result, "act", calls is None


def run(args):
    entries, docs, manifest = b.checked_manifest(args.root)
    if not 9 <= args.start < args.stop <= len(manifest["dev"]):
        raise ValueError("only untouched development indices 9 through 11")
    args.work.mkdir(parents=True, exist_ok=True)
    with args.trace.open("x", encoding="utf-8") as out:
        for ident in manifest["dev"][args.start:args.stop]:
            entry = entries[ident]
            for arm, (provider, model) in b.ARMS.items():
                directory = args.work / (ident + "-" + arm)
                directory.mkdir(exist_ok=False)
                namespace = "plan_" + uuid.uuid4().hex
                history, step, failed = [], 0, False
                for turn in range(len(entry["question"])):
                    phase, plan, done = "plan", [], False
                    for _ in range(b.MAX_TURN_STEPS):
                        if step >= b.MAX_STEPS:
                            failed = True
                            break
                        request = packet(entry, docs, turn, history, phase, plan)
                        path = directory / f"request-{step}.json"
                        path.write_text(json.dumps(request), encoding="utf-8")
                        base = [str(args.amp.resolve()), "--request", str(path.resolve()), "--model", model,
                                "--effort", "high", "--prompt-tokens", "2304", "--timeout-ms", "120000"]
                        review = subprocess.run([base[0], "validate", *base[1:], "--review"],
                                                check=True, capture_output=True, text=True, encoding="utf-8")
                        fingerprint = json.loads(review.stdout)["review_sha256"]
                        start = time.perf_counter()
                        proc = subprocess.run([base[0], "run", *base[1:], "--provider", provider,
                            "--review-sha256", fingerprint, "--once", str((directory / f"{step}.once").resolve()),
                            "--no-telemetry"], capture_output=True, text=True, encoding="utf-8")
                        elapsed = round((time.perf_counter() - start) * 1000)
                        try:
                            response = json.loads(proc.stdout)
                        except ValueError:
                            response = {"status": "invalid_output"}
                        source = response.get("contribution", {}).get("text", "")
                        new_plan, result, next_phase, done = advance(phase, source, entry, docs, namespace)
                        row = {"id": ident, "arm": arm, "step": step, "turn": turn, "phase": phase,
                               "packet_sha256": b.digest(request), "source": source, "result": result,
                               "status": response.get("status"), "receipt": response.get("receipt"),
                               "elapsed_ms": elapsed, "exit_code": proc.returncode}
                        out.write(json.dumps(row) + "\n")
                        out.flush()
                        history.append({"turn": turn, "phase": phase, "action": source, "result": result})
                        if new_plan is not None:
                            plan = new_plan
                        phase = next_phase
                        step += 1
                        if row["status"] != "completed":
                            failed = True
                            break
                        if done:
                            break
                    if not done:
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
        namespace = "replay_plan_" + uuid.uuid4().hex
        history, turns = [], [[] for _ in entry["question"]]
        phase, plan, turn, turn_steps, failed = "plan", [], 0, 0, False
        for step, row in enumerate(rows):
            if failed or turn >= len(turns) or step >= b.MAX_STEPS or row["step"] != step:
                raise ValueError("invalid ordering")
            if row["turn"] != turn or row["phase"] != phase:
                raise ValueError("phase mismatch")
            if row["packet_sha256"] != b.digest(packet(entry, docs, turn, history, phase, plan)):
                raise ValueError("packet mismatch")
            receipt = row.get("receipt") or {}
            if row["status"] == "capture_failed":
                if receipt or row["source"] or row["elapsed_ms"] is not None:
                    raise ValueError("invalid capture failure")
            else:
                if receipt.get("dispatch_count") != 1 or receipt.get("synthetic") is not False:
                    raise ValueError("invalid receipt")
                if row["status"] == "completed" and receipt.get("served_model") != b.ARMS[arm][1]:
                    raise ValueError("model mismatch")
            new_plan, result, next_phase, done = advance(phase, row["source"], entry, docs, namespace)
            if result != row["result"]:
                raise ValueError("tool replay mismatch")
            if phase == "act" and not done:
                try:
                    calls = b.decode(row["source"], b.schemas(entry, docs)) if row["source"] else []
                    if calls:
                        turns[turn].append(calls)
                except (ValueError, KeyError, TypeError):
                    pass
            history.append({"turn": turn, "phase": phase, "action": row["source"], "result": result})
            if new_plan is not None:
                plan = new_plan
            phase = next_phase
            turn_steps += 1
            if row["status"] != "completed":
                failed = True
            if done:
                turn += 1
                phase, plan, turn_steps = "plan", [], 0
            elif turn_steps >= b.MAX_TURN_STEPS:
                failed = True
        complete = not failed and turn == len(turns)
        scores[ident, arm] = complete and b.score(root, entry, turns, namespace + "_score")
        metrics[ident, arm] = {"calls": len(rows), "plans": sum(r["phase"] == "plan" for r in rows),
                               "unknown_latency_calls": sum(r["elapsed_ms"] is None for r in rows),
                               "elapsed_ms": sum(r["elapsed_ms"] or 0 for r in rows)}
    return scores, metrics


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--trace", type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--amp", type=Path)
    p.add_argument("--work", type=Path)
    p.add_argument("--start", type=int, default=9)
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
               for k in ("calls", "plans", "unknown_latency_calls", "elapsed_ms")}} for arm in b.ARMS}, indent=2))


if __name__ == "__main__":
    main()
