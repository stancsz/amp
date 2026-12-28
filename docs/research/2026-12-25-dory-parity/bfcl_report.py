"""Summarize paired BFCL traces using the official replay checker."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import statistics
from types import SimpleNamespace

import bfcl_harness as b
from evaluate import ARMS
from paired_stats import summarize


def percentile(values, fraction):
    values = sorted(values)
    return values[max(0, math.ceil(fraction * len(values)) - 1)]


def report(root, traces, selection):
    _, _, manifest = b.checked_manifest(root)
    ids = manifest["heldout"]
    ids = {"pilot": ids[:manifest["pilot_count"]],
           "confirmation": ids[manifest["pilot_count"]:], "full": ids}[selection]
    scores = b.replay(SimpleNamespace(root=root, trace=traces))
    expected = {(ident, arm) for ident in ids for arm in ARMS}
    if set(scores) != expected:
        raise ValueError("incomplete or unexpected selection")
    rows = defaultdict(list)
    for trace in traces:
        for line in trace.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            rows[row["id"], row["arm"]].append(row)
    paired = summarize({("heldout", ident, arm): value for (ident, arm), value in scores.items()},
                       [("heldout", ident) for ident in ids])
    arms = {}
    cases = []
    for ident in ids:
        cases.append({"id": ident, **{arm: {
            "solved": scores[ident, arm], "calls": len(rows[ident, arm]),
            "elapsed_ms": sum(r["elapsed_ms"] for r in rows[ident, arm])} for arm in ARMS}})
    for arm in ARMS:
        current = [r for ident in ids for r in rows[ident, arm]]
        task_times = [sum(r["elapsed_ms"] for r in rows[ident, arm]) for ident in ids]
        arms[arm] = {"calls": len(current), "elapsed_ms": sum(task_times),
                     "task_p50_ms": statistics.median(task_times),
                     "task_p95_ms": percentile(task_times, .95),
                     "statuses": dict(Counter(r["status"] for r in current)),
                     "input_tokens": sum((r.get("receipt") or {}).get("input_tokens") or 0 for r in current),
                     "output_tokens": sum((r.get("receipt") or {}).get("output_tokens") or 0 for r in current),
                     "confirmed_usd": None}
    return {"selection": selection, "paired": paired, "arms": arms, "cases": cases,
            "trace_sha256": [b.sha(path) for path in traces]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--trace", type=Path, nargs="+", required=True)
    p.add_argument("--selection", choices=("pilot", "confirmation", "full"), required=True)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    result = json.dumps(report(a.root, a.trace, a.selection), indent=2)
    if a.output:
        with a.output.open("x", encoding="utf-8") as f:
            f.write(result + "\n")
    else:
        print(result)


if __name__ == "__main__":
    main()
