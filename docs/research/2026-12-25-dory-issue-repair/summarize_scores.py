"""Summarize verified packet metrics and official SWE-bench report files."""
import argparse
import json
from pathlib import Path

import repair


def summarize(metrics, logs):
    cases, arms = {}, {}
    for key, row in metrics.items():
        ident, arm = key.split("/")
        report = logs / arm / ident / "report.json"
        if report.exists():
            scored = json.loads(report.read_text(encoding="utf8"))[ident]
            outcome = "resolved" if scored["resolved"] else "unresolved"
            if not scored.get("patch_successfully_applied"):
                outcome = "patch_apply_failed"
        elif row["empty_patch"]:
            outcome = "empty_patch"
        else:
            outcome = "grader_error"
        cases[key] = {**row, "grade": outcome}
    for arm in repair.ARMS:
        rows = [v for k, v in cases.items() if k.endswith("/" + arm)]
        arms[arm] = {"cases": len(rows), "resolved": sum(r["grade"] == "resolved" for r in rows),
                     "grader_errors": sum(r["grade"] == "grader_error" for r in rows),
                     "calls": sum(r["calls"] for r in rows), "elapsed_ms": sum(r["elapsed_ms"] for r in rows),
                     "repeated_actions": sum(r["repeated_actions"] for r in rows),
                     "tool_errors": sum(r["tool_errors"] for r in rows),
                     "missing_receipts": sum(r["missing_receipts"] for r in rows)}
    return {"arms": arms, "cases": cases}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--metrics", type=Path, required=True)
    p.add_argument("--logs", type=Path, required=True,
                   help="Directory containing dory/ and luna/ official run logs")
    args = p.parse_args()
    print(json.dumps(summarize(json.loads(args.metrics.read_text(encoding="utf8")), args.logs), indent=2))
