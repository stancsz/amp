"""Compare baseline and completion review on identical unused development IDs."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from types import SimpleNamespace

import bfcl_harness as b
import bfcl_review as review
import bfcl_plan_v2 as plan
from bfcl_diagnostics import analyze


def compare(root, baseline, alternate, mode="review"):
    _, _, manifest = b.checked_manifest(root)
    ids = manifest["dev"][7:]
    expected = {(ident, arm) for ident in ids for arm in b.ARMS}
    first = b.replay(SimpleNamespace(root=root, trace=[baseline]))
    second, _ = (plan if mode == "plan" else review).replay(root, alternate)
    if set(first) != expected or set(second) != expected:
        raise ValueError("requires the same five complete development pairs")
    result = {"ids": ids, "arms": {}}
    for arm in b.ARMS:
        arms = {}
        for name, path, scores in (("baseline", baseline, first), (mode, alternate, second)):
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            rows = [r for r in rows if r["arm"] == arm]
            diag = analyze([path])[arm]
            arms[name] = {"solved": sum(scores[i, arm] for i in ids), "calls": len(rows),
                          "review_calls": sum(r.get("phase") == "review" for r in rows),
                          "elapsed_ms": sum(r["elapsed_ms"] or 0 for r in rows),
                          "tool_diagnostics": dict(diag)}
            if mode == "plan":
                arms[name]["plan_calls"] = sum(r.get("phase") == "plan" for r in rows)
                arms[name]["unknown_latency_calls"] = sum(r["elapsed_ms"] is None for r in rows)
        arms[mode + "_only"] = sum(second[i, arm] and not first[i, arm] for i in ids)
        arms["baseline_only"] = sum(first[i, arm] and not second[i, arm] for i in ids)
        result["arms"][arm] = arms
    if mode == "plan":
        failed = {r["id"] for r in (json.loads(line) for line in alternate.read_text(
            encoding="utf-8").splitlines()) if r["status"] == "capture_failed"}
        eligible = [ident for ident in ids if ident not in failed]
        result["model_quality_subset"] = {"excluded_ids": sorted(failed), "pairs": len(eligible),
            "arms": {arm: {"baseline": sum(first[i, arm] for i in eligible),
                           "plan": sum(second[i, arm] for i in eligible)} for arm in b.ARMS}}
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--review", type=Path, required=True)
    p.add_argument("--mode", choices=("review", "plan"), default="review")
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    data = json.dumps(compare(args.root, args.baseline, args.review, args.mode), indent=2)
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            f.write(data + "\n")
    else:
        print(data)


if __name__ == "__main__":
    main()
