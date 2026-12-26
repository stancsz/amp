"""Sanitized post-run analysis of recorded tool errors, repeats and latency."""
import argparse
from collections import Counter
import json
from pathlib import Path
import statistics


def error_category(row):
    result, action = row.get("result") or {}, row.get("action") or {}
    if "error" not in result:
        return None
    error, detail = result["error"], result.get("detail", "")
    if error == "FileNotFoundError":
        return "requested_path_missing"
    if error in ("NotADirectoryError", "IsADirectoryError"):
        return "requested_path_wrong_type"
    if error == "ValueError":
        if not detail:
            return "invalid_action_or_response"
        if detail in ("invalid path", "path outside repository"):
            return "path_validation"
        if detail == "old text must occur exactly once":
            return "edit_match_failed"
        if detail == "invalid test selector":
            return "test_selector_validation"
        return "other_validation"
    if error in ("TimeoutExpired", "CalledProcessError", "JSONDecodeError"):
        return "tool_execution_or_capture"
    if error in ("PermissionError", "OSError"):
        return "filesystem_or_permission"
    return "other_error"


def analyze(rows):
    errors, error_ops, repeats, ops, receipts = Counter(), Counter(), Counter(), Counter(), Counter()
    histories, times, sizes = {}, [], []
    for row in rows:
        ident = row["id"]
        action = row.get("action") or {}
        op = action.get("op", "invalid")
        ops[op] += 1
        cat = error_category(row)
        if cat:
            errors[cat] += 1
            error_ops[op + "/" + cat] += 1
        key = json.dumps(action, sort_keys=True)
        seen = histories.setdefault(ident, {})
        if key in seen:
            previous = seen[key]
            repeats[("prior_error" if previous else "prior_success") +
                    ("/current_error" if cat else "/current_success")] += 1
        seen[key] = bool(cat)
        receipt = row.get("receipt") or {}
        receipts[str(receipt.get("served_model")) + "/" + str(receipt.get("dispatch_count"))] += 1
        times.append(row["elapsed_ms"])
        sizes.append(len(row.get("source") or ""))
    return {"calls": len(rows), "errors": dict(errors), "error_operations": dict(error_ops),
            "repeats": dict(repeats), "operations": dict(ops), "receipts": dict(receipts),
            "mean_call_ms": statistics.mean(times) if times else None,
            "median_call_ms": statistics.median(times) if times else None,
            "mean_response_chars": statistics.mean(sizes) if sizes else None}


def load(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--confirmation", type=Path, required=True)
    p.add_argument("--pilot", type=Path, required=True)
    a = p.parse_args()
    confirmation, pilot = load(a.confirmation), load(a.pilot)
    print(json.dumps({name: {arm: analyze([r for r in rows if r["arm"] == arm])
          for arm in ("dory", "luna")} for name, rows in
          (("confirmation", confirmation), ("pilot", pilot))}, indent=2))
