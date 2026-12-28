"""Summarize official paired grades and observed runtime metrics."""
import argparse
import json
import math
from pathlib import Path

from protocol import ARMS, CASES


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def binomial_cdf(k, n, p):
    return sum(math.comb(n, i) * p**i * (1-p)**(n-i) for i in range(k+1))


def upper(k, n, alpha=.025):
    if k == n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if binomial_cdf(k, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def summarize(run, reconciliation, grades):
    rec, official = read(reconciliation / "reconciliation.json"), read(grades / "grades.json")
    metrics = {arm: {"assigned": 0, "resolved": 0, "graded": 0, "calls": 0, "elapsed_ms": 0,
                     "wall_ms": 0, "repeated_actions": 0, "tool_errors": 0, "infrastructure": 0}
               for arm in ARMS}
    valid = {}
    for group in rec["groups"]:
        case, arm = group["case"], group["arm"]
        m = metrics[arm]
        m["assigned"] += 1
        if group["status"] == "missing":
            m["infrastructure"] += 1
            continue
        directory = run / (case + "-" + arm)
        outcome = read(directory / "outcome.json")
        m["calls"] += outcome["calls"]
        m["wall_ms"] += outcome["wall_ms"]
        seen = set()
        trace = directory / "trace.jsonl"
        lines = trace.read_text(encoding="utf8").splitlines() if trace.exists() else []
        for line in lines:
            row = json.loads(line)
            m["elapsed_ms"] += row["elapsed_ms"]
            action = json.dumps(row["action"], sort_keys=True)
            m["repeated_actions"] += action in seen
            seen.add(action)
            m["tool_errors"] += bool(row["result"].get("error"))
        report = official[arm]["reports"].get(case)
        empty = group.get("empty_patch", False)
        infra = group["status"].startswith("infrastructure") or group["status"] == "context_overflow" or (not report and not empty)
        if infra:
            m["infrastructure"] += 1
        if empty and not report:
            if not infra:
                valid[(case, arm)] = False
        elif report and isinstance(report.get("resolved"), bool):
            m["graded"] += 1
            m["resolved"] += report["resolved"]
            if not infra:
                valid[(case, arm)] = report["resolved"]
    cases = {case for case, _ in valid}
    paired = [(valid[case, "amp"], valid[case, "direct"]) for case in cases
              if (case, "amp") in valid and (case, "direct") in valid]
    n = len(paired)
    amp_only = sum(a and not b for a, b in paired)
    direct_only = sum(b and not a for a, b in paired)
    interval = None if not n else [1-upper(n-amp_only, n)-upper(direct_only, n),
                                  upper(amp_only, n) - (1-upper(n-direct_only, n))]
    return {"arms": metrics, "paired_valid": n, "planned_pairs": CASES, "amp_only": amp_only,
            "direct_only": direct_only, "paired_difference": (amp_only-direct_only)/n if n else None,
            "conservative_95_interval": interval, "official_exit_codes": {a: official[a]["exit_code"] for a in ARMS}}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("reconciliation", type=Path)
    p.add_argument("grades", type=Path)
    args = p.parse_args()
    print(json.dumps(summarize(args.run, args.reconciliation, args.grades), indent=2))
