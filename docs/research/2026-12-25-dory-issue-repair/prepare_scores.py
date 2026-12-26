"""Verify recorded packets/receipts and prepare separate official grader inputs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import repair


def prepare(prompts, trace, work, output):
    issues = json.loads(prompts.read_text(encoding="utf8"))
    by_id = {i["instance_id"]: i for i in issues}
    if list(by_id) != list(repair.IMAGES):
        raise ValueError("unexpected selection")
    groups = {}
    for line in trace.read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        key = row["id"], row["arm"]
        if key[0] not in by_id or key[1] not in repair.ARMS:
            raise ValueError("unexpected case")
        groups.setdefault(key, []).append(row)
    expected = {(i, a) for i in by_id for a in repair.ARMS}
    if set(groups) != expected:
        raise ValueError("incomplete paired run")
    summary, predictions = {}, {a: [] for a in repair.ARMS}
    for (ident, arm), rows in groups.items():
        history, ops, seen, repeats, errors = [], Counter(), set(), 0, 0
        for step, row in enumerate(rows):
            if row["step"] != step or step >= repair.MAX_CALLS:
                raise ValueError("invalid step")
            if row["packet_sha256"] != repair.fingerprint(repair.prompt(by_id[ident], history)):
                raise ValueError("packet mismatch")
            receipt = row.get("receipt") or {}
            if row["status"] == "completed":
                if (receipt.get("dispatch_count") != 1 or receipt.get("synthetic") is not False
                    or receipt.get("served_model") != repair.ARMS[arm][1]):
                    raise ValueError("receipt mismatch")
            elif step != len(rows) - 1:
                raise ValueError("continued after inference failure")
            action = row["action"]
            ops[action.get("op", "invalid")] += 1
            key = json.dumps(action, sort_keys=True)
            repeats += key in seen
            seen.add(key)
            errors += bool(isinstance(row["result"], dict) and "error" in row["result"])
            if row["status"] == "completed":
                history.append(row)
        directory = work / (ident + "-" + arm)
        status = json.loads((directory / "status.json").read_text(encoding="utf8"))
        patch = (directory / "patch.diff").read_text(encoding="utf8")
        if status["calls"] != len(rows) or status["patch_sha256"] != hashlib.sha256(patch.encode()).hexdigest():
            raise ValueError("patch or call count mismatch")
        if status["status"] == "finished" and rows[-1]["action"].get("op") != "finish":
            raise ValueError("finish mismatch")
        predictions[arm].append({"instance_id": ident, "model_name_or_path": arm, "model_patch": patch})
        summary[ident + "/" + arm] = {"status": status["status"], "calls": len(rows),
            "elapsed_ms": sum(r["elapsed_ms"] for r in rows), "operations": dict(ops),
            "repeated_actions": repeats, "tool_errors": errors, "patch_sha256": status["patch_sha256"],
            "empty_patch": not bool(patch.strip()),
            "missing_receipts": sum(not r.get("receipt") for r in rows)}
    output.mkdir(parents=True, exist_ok=True)
    for arm, rows in predictions.items():
        with (output / ("predictions-" + arm + ".jsonl")).open("x", encoding="utf8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for key in ("prompts", "trace", "work", "output"):
        p.add_argument("--" + key, type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(prepare(a.prompts, a.trace, a.work, a.output), indent=2))
