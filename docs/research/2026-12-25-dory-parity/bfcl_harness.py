"""Run or replay a pinned BFCL multi-turn subset through the same AMP scaffold.

The official checkout is supplied locally. Gold calls are loaded only by replay.
All tool effects occur in BFCL's in-memory simulators.
"""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

from evaluate import ARMS, digest

COMMIT = "f7cf7359b7ac615a0b294831c5ba2bc95ee4a000"
CLASSES = {"MessageAPI", "TwitterAPI", "TicketAPI", "TravelAPI", "VehicleControlAPI", "TradingBot"}
MAX_STEPS = 50
MAX_TURN_STEPS = 12
ROOT = Path(__file__).with_name("bfcl-manifest.json")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(root):
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if commit != COMMIT:
        raise ValueError("BFCL checkout revision mismatch")
    sys.path.insert(0, str(root))
    from bfcl_eval.constants.executable_backend_config import MULTI_TURN_FUNC_DOC_FILE_MAPPING
    path = root / "bfcl_eval/data/BFCL_v4_multi_turn_base.json"
    entries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    entries = {r["id"]: r for r in entries if set(r["involved_classes"]) <= CLASSES}
    docs = {}
    for cls in CLASSES:
        file = root / "bfcl_eval/data/multi_turn_func_doc" / MULTI_TURN_FUNC_DOC_FILE_MAPPING[cls]
        docs[cls] = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()]
    return entries, docs, sha(path)


def manifest(entries, docs, data_sha):
    ids = sorted(entries, key=lambda x: hashlib.sha256(("amp-dory-bfcl-v1:" + x).encode()).digest())
    return {"commit": COMMIT, "data_sha256": data_sha, "docs_sha256": digest(docs),
            "selection": "All base cases limited to the six in-memory API classes; hash-ranked",
            "dev": ids[:12], "heldout": ids[12:], "max_steps": MAX_STEPS,
            "max_turn_steps": MAX_TURN_STEPS, "reasoning_budget": 256,
            "prompt_tokens": 2304, "timeout_ms": 120000, "decoding": "explicit JSON schema",
            "loops": 4, "repeat_penalty": 1.1, "packet_version": 5,
            "pilot_count": 12,
            "criterion": "paired conservative 95% lower bound Dory minus Luna >= -0.05"}


def schemas(entry, docs):
    result = {}
    for cls in entry["involved_classes"]:
        for doc in docs[cls]:
            result[doc["name"]] = {"description": doc["description"], "parameters": doc["parameters"]}
    return result


def compact_history(history):
    seen, result = set(), []
    for item in history:
        try:
            action = json.loads(item["action"])
        except ValueError:
            action = item["action"]
        repeats = []
        if isinstance(action, dict) and isinstance(action.get("calls"), list):
            for call in action["calls"]:
                key = json.dumps(call, sort_keys=True)
                if key in seen:
                    repeats.append(call)
                seen.add(key)
        values = []
        for value in item["result"]:
            try:
                values.append(json.loads(value))
            except (ValueError, TypeError):
                values.append(value)
        entry = {"turn": item["turn"], "action": action, "result": values}
        if repeats:
            entry["previously_requested_identical_calls"] = repeats
        result.append(entry)
    return result


def packet(entry, docs, turn, history, version=5):
    shown_history = compact_history(history) if version >= 4 else history
    task = ("Act as the assistant for this multi-turn tool task. Use only the listed simulated "
            "functions. Return exactly one JSON object, either {\"calls\":[{\"name\":\"function_name\","
            "\"arguments\":{}}]} to invoke one or more functions, or {\"done\":true} when the "
            "current user turn is complete. Use tool results to resolve dependencies. Do not "
            "invent identifiers. If the user request cannot be fulfilled, finish the turn. " +
            (("Inspect the latest tool results before each action. If a call reports an error, "
              "satisfy its prerequisites before retrying. Avoid repeating successful actions. "
              "Check the user's conditions against actual results before acting. ") if version >= 2 else "") +
            (("History flags identical prior calls for review. Repeat a call when the current "
              "state or user request makes repetition necessary. ") if version >= 4 else "") +
            "Functions: " + json.dumps(schemas(entry, docs), separators=(",", ":")) +
            " User turns so far: " + json.dumps(entry["question"][:turn + 1], separators=(",", ":")) +
            " Prior actions and tool results: " + json.dumps(shown_history, separators=(",", ":")) +
            ((" Current user request: " + json.dumps(entry["question"][turn], separators=(",", ":")) +
              " Latest action and result: " + json.dumps(shown_history[-1] if shown_history else None,
                                                          separators=(",", ":")) +
              " If the request is satisfied, return {\"done\":true}. An identical lookup usually "
              "returns the same result unless state changed. Repetition remains available if needed.")
             if version >= 5 else ""))
    return {"schema_version": 1, "operation": "prompt", "goal": "Complete the current tool task",
            "payload": {"task": task}}


def decode(source, allowed, strict=True):
    import re
    match = re.fullmatch(r"```(?:json)?\s*\n(.*?)\n```", source.strip(), re.S)
    def unique(pairs):
        value = dict(pairs)
        if len(value) != len(pairs):
            raise ValueError("duplicate key")
        return value
    obj = json.loads(match.group(1) if match else source, object_pairs_hook=unique if strict else None)
    if obj == {"done": True}:
        return None
    if set(obj) != {"calls"} or not isinstance(obj["calls"], list) or not 1 <= len(obj["calls"]) <= 8:
        raise ValueError("invalid calls")
    calls = []
    for call in obj["calls"]:
        if set(call) != {"name", "arguments"} or call["name"] not in allowed:
            raise ValueError("unknown function")
        name, args = call["name"], call["arguments"]
        if not name.isidentifier() or name.startswith("_") or not isinstance(args, dict):
            raise ValueError("invalid function")
        props = allowed[name]["parameters"].get("properties", {})
        if any(not k.isidentifier() or k.startswith("_") or k not in props for k in args):
            raise ValueError("invalid arguments")
        # JSON values repr to Python literals. Never evaluate model-supplied source.
        calls.append(name + "(" + ", ".join(k + "=" + repr(v) for k, v in args.items()) + ")")
    return calls


def execute(entry, calls, namespace):
    from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_utils import execute_multi_turn_func_call
    result, _ = execute_multi_turn_func_call(
        calls, entry["initial_config"], entry["involved_classes"], namespace, entry["id"])
    return result


def score(root, entry, turns, namespace):
    from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_checker import (
        multi_turn_checker, multi_turn_irrelevance_checker)
    path = root / "bfcl_eval/data/possible_answer/BFCL_v4_multi_turn_base.json"
    # Gold is never read by the live runner.
    with path.open(encoding="utf-8") as f:
        gold = next(json.loads(line)["ground_truth"] for line in f if json.loads(line)["id"] == entry["id"])
    result = multi_turn_checker(turns, gold, entry, "multi_turn_base", namespace)
    irrelevant = multi_turn_irrelevance_checker(turns, gold)
    return bool(result["valid"] and irrelevant["valid"])


def checked_manifest(root):
    entries, docs, data_sha = load(root)
    expected = manifest(entries, docs, data_sha)
    actual = json.loads(ROOT.read_text(encoding="utf-8"))
    if actual != expected:
        raise ValueError("manifest mismatch")
    return entries, docs, actual


def run(args):
    entries, docs, plan = checked_manifest(args.root)
    ids = plan[args.set][args.start:args.stop]
    if not ids:
        raise ValueError("empty selection")
    args.work.mkdir(parents=True, exist_ok=True)
    with args.trace[0].open("x", encoding="utf-8") as out:
        for ident in ids:
            entry = entries[ident]
            for arm, (provider, model) in ARMS.items():
                if args.arm != "both" and args.arm != arm:
                    continue
                namespace = "amp_" + uuid.uuid4().hex
                history, step = [], 0
                directory = args.work / (ident + "-" + arm)
                directory.mkdir(exist_ok=False)
                failed = False
                for turn in range(len(entry["question"])):
                    for turn_step in range(MAX_TURN_STEPS):
                        if step >= MAX_STEPS:
                            failed = True
                            break
                        request = packet(entry, docs, turn, history)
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
                        try:
                            calls = decode(source, schemas(entry, docs)) if source else []
                            result = execute(entry, calls, namespace) if calls else []
                        except (ValueError, KeyError, TypeError):
                            calls, result = [], ["Invalid action"]
                        row = {"id": ident, "arm": arm, "set": args.set, "step": step, "turn": turn,
                               "packet_version": 5, "packet_sha256": digest(request), "source": source, "result": result,
                               "status": response.get("status"), "receipt": response.get("receipt"),
                               "elapsed_ms": elapsed, "exit_code": proc.returncode}
                        out.write(json.dumps(row) + "\n")
                        out.flush()
                        history.append({"turn": turn, "action": source, "result": result})
                        step += 1
                        if response.get("status") != "completed":
                            failed = True
                            break
                        if calls is None:
                            break
                    else:
                        failed = True
                    if failed:
                        break
                print(ident, arm, step, "incomplete" if failed else "complete", flush=True)


def replay(args):
    entries, docs, plan = checked_manifest(args.root)
    groups = {}
    for path in args.trace:
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            ident, arm = row["id"], row["arm"]
            if ident not in plan[row["set"]] or arm not in ARMS:
                raise ValueError("unexpected case or arm")
            groups.setdefault((ident, arm), []).append(row)
    scores = {}
    for (ident, arm), rows in groups.items():
        entry = entries[ident]
        namespace = "replay_" + uuid.uuid4().hex
        history, turns = [], [[] for _ in entry["question"]]
        turn, turn_steps, incomplete = 0, 0, False
        for step, row in enumerate(rows):
            if incomplete or step >= MAX_STEPS or turn >= len(turns) or row["step"] != step or row["turn"] != turn:
                raise ValueError("invalid ordering")
            if row["packet_sha256"] != digest(packet(entry, docs, turn, history, row.get("packet_version", 1))):
                raise ValueError("packet mismatch")
            receipt = row.get("receipt") or {}
            if receipt.get("dispatch_count") != 1 or receipt.get("synthetic") is not False:
                raise ValueError("invalid receipt")
            if row["status"] == "completed" and receipt.get("served_model") != ARMS[arm][1]:
                raise ValueError("model mismatch")
            try:
                calls = decode(row["source"], schemas(entry, docs),
                               strict=row.get("packet_version", 1) >= 3) if row["source"] else []
                result = execute(entry, calls, namespace) if calls else []
            except (ValueError, KeyError, TypeError):
                calls, result = [], ["Invalid action"]
            if result != row["result"]:
                raise ValueError("result mismatch")
            if calls:
                turns[turn].append(calls)
            history.append({"turn": turn, "action": row["source"], "result": result})
            turn_steps += 1
            if row["status"] != "completed":
                incomplete = True
            if calls is None:
                turn += 1
                turn_steps = 0
            elif turn_steps >= MAX_TURN_STEPS:
                incomplete = True
        complete = not incomplete and turn == len(turns)
        scores[ident, arm] = complete and score(args.root, entry, turns, namespace + "_score")
    return scores


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--freeze", action="store_true")
    p.add_argument("--execute", action="store_true")
    p.add_argument("--amp", type=Path)
    p.add_argument("--work", type=Path)
    p.add_argument("--trace", type=Path, nargs="+")
    p.add_argument("--set", choices=("dev", "heldout"), default="dev")
    p.add_argument("--arm", choices=("both", "dory", "luna"), default="both")
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--stop", type=int)
    args = p.parse_args()
    if args.freeze:
        entries, docs, data_sha = load(args.root)
        with ROOT.open("x", encoding="utf-8") as f:
            json.dump(manifest(entries, docs, data_sha), f, indent=2)
            f.write("\n")
    elif args.execute:
        if not args.amp or not args.work or not args.trace or len(args.trace) != 1:
            p.error("execute requires --amp, --work and one --trace")
        if args.set == "heldout" and args.arm != "both":
            p.error("heldout requires both arms")
        run(args)
    else:
        if not args.trace:
            p.error("replay requires --trace")
        scores = replay(args)
        print(json.dumps({"pairs": sum((ident, "luna") in scores for ident, a in scores if a == "dory"),
            "cases": {arm: sum(a == arm for ident, a in scores) for arm in ARMS},
            "solved": {arm: sum(v for (ident, a), v in scores.items() if a == arm) for arm in ARMS}}))


if __name__ == "__main__":
    main()
