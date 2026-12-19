"""Compare matched outcomes without executing submissions or calling a provider."""
import argparse
import json
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/research/2026-12-19-r56"


def archived():
    data = json.loads((ARCHIVE / "records.json").read_text(encoding="utf8"))
    controls = json.loads((ARCHIVE / "local.json").read_text(encoding="utf8"))
    for row in data:
        calls = row["calls"]
        first = calls.get("s", calls["l"])
        retry = calls.get("u", first)["result"][0]
        assisted = calls.get("v", first)["result"][0]
        correction = controls.get(str(row["id"]) + "s", [False])[0]
        hint = calls.get("z")
        yield dict(case=str(row["id"]), retry=retry, local=retry or correction,
                   assisted=assisted, calls=int(hint is not None),
                   hint_tokens=hint["input"] + hint["output"] if hint else 0)


def compare(rows):
    seen = set()
    results = {}
    tokens = 0
    calls = 0
    for name in ("retry", "local"):
        results[name] = {"hint_only": [], "control_only": [], "both_pass": 0, "both_fail": 0}
    for row in rows:
        case = row["case"]
        if not isinstance(case, str) or not case.strip() or case in seen:
            raise ValueError("Each matched case needs a distinct nonempty ID")
        seen.add(case)
        if any(type(row[key]) is not bool for key in ("retry", "local", "assisted")):
            raise ValueError("Score all three arms with booleans")
        if type(row["calls"]) is not int or row["calls"] not in (0, 1):
            raise ValueError("Each assisted arm allows zero or one hint")
        cost = row["hint_tokens"]
        if cost is not None and (type(cost) is not int or cost < 0):
            raise ValueError("Use a nonnegative token count or null")
        calls += row["calls"]
        tokens = None if cost is None or tokens is None else tokens + cost
        for key, result in results.items():
            if row[key] == row["assisted"]:
                result["both_pass" if row[key] else "both_fail"] += 1
            else:
                result["hint_only" if row["assisted"] else "control_only"].append(case)
    if not seen:
        raise ValueError("No matched cases")
    return dict(cases=len(seen), hint_calls=calls, hint_tokens=tokens, comparisons=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="Matched JSONL. Default replays R5/R6.")
    args = parser.parse_args()
    rows = (json.loads(line) for line in args.file.read_text(encoding="utf8").splitlines()) if args.file else archived()
    report = compare(rows)
    report["source"] = "provided" if args.file else "R5/R6 retrospective"
    print(json.dumps(report, indent=2))
