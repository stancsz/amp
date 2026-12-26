"""Development-only typed BFCL controller. References address observed tool results."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "2026-12-25-dory-parity"))
import bfcl_harness as b
from jsonschema import Draft202012Validator


def normalize(schema):
    if isinstance(schema, list):
        return [normalize(v) for v in schema]
    if not isinstance(schema, dict):
        return schema
    result = {k: normalize(v) for k, v in schema.items()}
    if "type" in result:
        result["type"] = {"dict": "object", "list": "array", "float": "number",
                          "tuple": "array"}.get(result["type"], result["type"])
    if result.get("type") == "object" and "properties" in result:
        result.setdefault("additionalProperties", False)
    return result


def observed(history):
    values = {}
    def visit(value, path):
        if isinstance(value, dict):
            for k, v in value.items():
                visit(v, path + "/" + str(k).replace("~", "~0").replace("/", "~1"))
        elif isinstance(value, list):
            for i, v in enumerate(value):
                visit(v, path + "/" + str(i))
        else:
            values[path] = value
    for step, row in enumerate(history):
        for i, item in enumerate(row["result"]):
            if isinstance(item, str):
                try:
                    item = json.loads(item)
                except ValueError:
                    continue
            visit(item, f"s{step}/{i}")
    return values


def resolve(value, values):
    if isinstance(value, dict):
        if set(value) == {"$ref"}:
            ref = value["$ref"]
            if not isinstance(ref, str) or ref not in values:
                raise ValueError("unknown observation reference")
            return values[ref]
        return {k: resolve(v, values) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve(v, values) for v in value]
    return value


def prepare(source, allowed, history):
    obj = json.loads(source)
    if obj == {"done": True}:
        return None
    if not isinstance(obj, dict) or set(obj) != {"calls"} or not isinstance(obj["calls"], list):
        raise ValueError("expected calls or done")
    if not 1 <= len(obj["calls"]) <= 8:
        raise ValueError("invalid call count")
    values = observed(history)
    resolved = []
    for call in obj["calls"]:
        if not isinstance(call, dict) or set(call) != {"name", "arguments"}:
            raise ValueError("invalid call")
        name = call["name"]
        if not isinstance(name, str) or name not in allowed:
            raise ValueError("unknown tool")
        args = resolve(call["arguments"], values)
        errors = sorted(Draft202012Validator(normalize(allowed[name]["parameters"])).iter_errors(args),
                        key=lambda e: str(list(e.absolute_path)))
        if errors:
            e = errors[0]
            raise ValueError("argument " + "/".join(map(str, e.absolute_path)) + " violates " + str(e.validator))
        resolved.append({"name": name, "arguments": args})
    return b.decode(json.dumps({"calls": resolved}), allowed)


def packet(entry, docs, turn, history):
    req = b.packet(entry, docs, turn, history)
    values = observed(history)
    # Only recent observations are advertised. Older references remain resolvable.
    recent = [(k, v) for k, v in values.items()
              if isinstance(v, (str, int, float)) and not isinstance(v, bool)]
    recent.sort(key=lambda kv: (not any(x in kv[0].lower().split("/")[-1] for x in ("id", "name")), -int(kv[0].split("/")[0][1:])))
    refs = dict(recent[:48])
    req["payload"]["task"] += (
        ' The executor validates argument types and required fields before any tool runs. '
        'For an observed scalar argument you may use {"$ref":"s0/0/id"} with an exact '
        'reference from the observations below. Use literal values when appropriate. '
        'References are read-only and cannot refer to results of calls in the same batch. '
        'Repeated calls are allowed when needed. Correct any executor error before continuing. '
        'Observed scalar references: ' + json.dumps(refs, separators=(",", ":")))
    return req


def advance(source, entry, docs, history, namespace):
    try:
        calls = prepare(source, b.schemas(entry, docs), history)
        result = b.execute(entry, calls, namespace) if calls else []
        return calls, result
    except (ValueError, KeyError, TypeError) as e:
        return [], ["Executor rejected action: " + str(e)[:160]]


def run(args):
    entries, docs, manifest = b.checked_manifest(args.root)
    if not 7 <= args.start < args.stop <= 12:
        raise ValueError("only development indices 7 through 11 are permitted")
    args.work.mkdir(parents=True, exist_ok=True)
    with args.trace.open("x", encoding="utf-8") as out:
        for ident in manifest["dev"][args.start:args.stop]:
            entry = entries[ident]
            for arm, (provider, model) in b.ARMS.items():
                directory = args.work / (ident + "-" + arm)
                directory.mkdir(exist_ok=False)
                namespace = "typed_" + uuid.uuid4().hex
                history, step, failed = [], 0, False
                for turn in range(len(entry["question"])):
                    for _ in range(b.MAX_TURN_STEPS):
                        if step >= b.MAX_STEPS:
                            failed = True
                            break
                        request = packet(entry, docs, turn, history)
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
                            "--no-telemetry"], capture_output=True, text=True, encoding="utf-8", errors="replace")
                        elapsed = round((time.perf_counter() - start) * 1000)
                        try:
                            response = json.loads(proc.stdout)
                        except ValueError:
                            response = {"status": "invalid_output"}
                        source = response.get("contribution", {}).get("text", "")
                        calls, result = advance(source, entry, docs, history, namespace)
                        row = {"id": ident, "arm": arm, "step": step, "turn": turn,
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
                        if calls is None:
                            break
                    else:
                        failed = True
                    if failed:
                        break
                print(ident, arm, step, "incomplete" if failed else "complete", flush=True)


def replay(root, trace):
    entries, docs, manifest = b.checked_manifest(root)
    groups = {}
    for line in trace.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        key = row["id"], row["arm"]
        if key[0] not in manifest["dev"][7:] or key[1] not in b.ARMS:
            raise ValueError("unexpected case")
        groups.setdefault(key, []).append(row)
    scores, metrics = {}, {}
    for (ident, arm), rows in groups.items():
        entry = entries[ident]
        namespace = "typed_replay_" + uuid.uuid4().hex
        history, turns = [], [[] for _ in entry["question"]]
        turn, turn_steps, failed = 0, 0, False
        tool_calls, repeats, rejected, seen = 0, 0, 0, set()
        for step, row in enumerate(rows):
            if failed or turn >= len(turns) or step >= b.MAX_STEPS or row["step"] != step or row["turn"] != turn:
                raise ValueError("invalid ordering")
            if row["packet_sha256"] != b.digest(packet(entry, docs, turn, history)):
                raise ValueError("packet mismatch")
            receipt = row.get("receipt") or {}
            if receipt.get("dispatch_count") != 1 or receipt.get("synthetic") is not False:
                raise ValueError("invalid receipt")
            if row["status"] == "completed" and receipt.get("served_model") != b.ARMS[arm][1]:
                raise ValueError("model mismatch")
            calls, result = advance(row["source"], entry, docs, history, namespace)
            if result != row["result"]:
                raise ValueError("result mismatch")
            if calls:
                turns[turn].append(calls)
                for call in calls:
                    tool_calls += 1
                    repeats += call in seen
                    seen.add(call)
            if result and isinstance(result[0], str) and result[0].startswith("Executor rejected"):
                rejected += 1
            history.append({"turn": turn, "action": row["source"], "result": result})
            turn_steps += 1
            if row["status"] != "completed":
                failed = True
            if calls is None:
                turn += 1
                turn_steps = 0
            elif turn_steps >= b.MAX_TURN_STEPS:
                failed = True
        scores[ident, arm] = not failed and turn == len(turns) and b.score(root, entry, turns, namespace + "_score")
        metrics[ident, arm] = {"calls": len(rows), "tool_calls": tool_calls, "repeats": repeats,
                              "rejected": rejected, "elapsed_ms": sum(r["elapsed_ms"] for r in rows)}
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
                 for k in ("calls", "tool_calls", "repeats", "rejected", "elapsed_ms")}}
              for arm in b.ARMS}, indent=2))


if __name__ == "__main__":
    main()
