"""Offline, read-only classification of saved pilot traces. Never dispatches."""
import argparse
from collections import Counter
import json
from pathlib import Path


def json_shape(text):
    try:
        json.loads(text)
        return "single_json"
    except (ValueError, TypeError):
        pass
    decoder = json.JSONDecoder()
    position = 0
    objects = 0
    try:
        while position < len(text):
            while position < len(text) and text[position].isspace():
                position += 1
            if position == len(text):
                break
            value, position = decoder.raw_decode(text, position)
            if not isinstance(value, dict):
                return "other_invalid"
            objects += 1
    except ValueError:
        return "other_invalid"
    return "concatenated_objects" if objects > 1 else "other_invalid"


def summarize(rows):
    actions = Counter()
    errors = Counter()
    shapes = Counter()
    failures = []
    for row in rows:
        action = row.get("action") or {}
        result = row.get("result") or {}
        actions[action.get("op", "none")] += 1
        if result.get("error"):
            errors[result["error"]] += 1
            if result["error"] == "JSONDecodeError":
                shapes[json_shape(row.get("source", ""))] += 1
        if row.get("status") != "completed":
            receipt = row.get("receipt") or {}
            failures.append({"step": row.get("step"), "exit_code": row.get("exit_code"),
                             "outcome": receipt.get("outcome"), "served_model_present": bool(receipt.get("served_model")),
                             "dispatch_count": receipt.get("dispatch_count")})
    return {"rows": len(rows), "actions": dict(actions), "tool_or_parse_errors": dict(errors),
            "invalid_json_shapes": dict(shapes), "dispatch_failures": failures}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("trace_root", type=Path)
    args = parser.parse_args()
    result = {}
    for trace in sorted(args.trace_root.glob("*/trace.jsonl")):
        rows = [json.loads(line) for line in trace.read_text(encoding="utf8").splitlines()]
        result[trace.parent.name] = summarize(rows)
    if not result:
        parser.error("no traces found")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
