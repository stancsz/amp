"""Offline verification planning and timing summaries. No commands are executed."""
import argparse
import json
import math
import statistics
import sys


def nonnegative(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError("expected finite nonnegative number")
    return value


def boolean(value):
    if not isinstance(value, bool):
        raise ValueError("expected boolean")
    return value


def choose(state):
    """Choose the next useful verification boundary for an unresolved claim."""
    for key in ("accepted", "prerequisite_blocked", "local_evidence_current", "boundary_changed",
                "integration_evidence_current", "full_required", "full_needed_for_claim",
                "full_evidence_current", "time_at_risk", "budget_exhausted", "evidence_fresh"):
        if key in state:
            boolean(state[key])
    for key in ("same_cause_failures", "expensive_no_evidence"):
        if key in state:
            nonnegative(state[key])
    if state.get("prerequisite_blocked"):
        return "blocked"
    if state.get("same_cause_failures", 0) >= 2 or state.get("expensive_no_evidence", 0) >= 2:
        return "diagnose"
    if state.get("time_at_risk") or state.get("budget_exhausted"):
        return "replan"
    # Explicit final checks remain required, after their prerequisites are ready.
    for key in ("cache_identity", "current_identity"):
        if key in state and not isinstance(state[key], dict):
            raise ValueError("expected identity object")
    if not state.get("evidence_fresh") and not current_evidence(
        state.get("cache_identity", {}), state.get("current_identity", {})
    ):
        return "local"
    if not state.get("local_evidence_current"):
        return "local"
    if state.get("boundary_changed") and not state.get("integration_evidence_current"):
        return "integration"
    if state.get("full_required") and not state.get("full_evidence_current"):
        return "full"
    if state.get("full_needed_for_claim") and not state.get("full_evidence_current"):
        return "full"
    return "accept"


def current_evidence(recorded, current):
    """A cache entry is usable only for the same complete input identity."""
    keys = ("source", "config", "dependencies")
    return all(isinstance(recorded.get(k), str) and bool(recorded[k])
               and recorded[k] == current.get(k) for k in keys)


def summarize(events):
    """Intervals use a shared monotonic clock. Overlap counts once in wall time."""
    intervals = []
    totals = {}
    for event in events:
        start, end = event["start"], event["end"]
        nonnegative(start)
        nonnegative(end)
        if end < start:
            raise ValueError("invalid interval")
        intervals.append((start, end))
        kind = event["kind"]
        bucket = totals.setdefault(kind, {"count": 0, "seconds": 0})
        bucket["count"] += 1
        bucket["seconds"] += end - start
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return {
        "wall_seconds": max(e for _, e in intervals) - min(s for s, _ in intervals) if intervals else None,
        "active_union_seconds": sum(e - s for s, e in merged) if intervals else None,
        "by_kind": totals,
        "note": "Per-kind durations may overlap. Missing token and cost data are unknown.",
    }


def paired_report(pairs):
    """Summarize matched observations; failures remain in the success denominator."""
    result = {}
    for arm in ("baseline", "revised"):
        rows = [pair[arm] for pair in pairs]
        for row in rows:
            boolean(row["accepted"])
            nonnegative(row["seconds"])
            if "claimed_success" in row:
                boolean(row["claimed_success"])
            for key in ("full_count", "full_seconds", "retry_seconds", "blocked_seconds",
                        "executor_tokens", "advisor_tokens", "cost"):
                if row.get(key) is not None:
                    nonnegative(row[key])
        times = sorted(row["seconds"] for row in rows if row["accepted"])
        if any(row["seconds"] < 0 for row in rows):
            raise ValueError("negative elapsed time")
        metrics = {
            "tasks": len(rows), "accepted": len(times),
            "median_accepted_seconds": statistics.median(times) if times else None,
            "p95_accepted_seconds": times[math.ceil(.95 * len(times)) - 1] if times else None,
            "false_successes": sum(bool(row.get("claimed_success")) and not row["accepted"] for row in rows),
        }
        for key in ("full_count", "full_seconds", "retry_seconds", "blocked_seconds",
                    "executor_tokens", "advisor_tokens", "cost"):
            values = [row.get(key) for row in rows]
            metrics[key] = sum(values) if values and all(value is not None for value in values) else None
        result[arm] = metrics
    return result


def journal_report(state):
    rows = state["execution"]
    starts = {}
    finished = {}
    guidance = {}
    used = set()
    missed, late, unnecessary, reused = [], [], [], []
    for index, row in enumerate(rows):
        attempt, status, data = row["attempt"], row["status"], row["evidence"]
        if status == "guided":
            guidance[data["receipt"]] = index
        elif status == "started":
            starts[attempt] = (index, data)
        elif status in ("verified", "error", "expected"):
            finished[attempt] = status
    for attempt, (index, data) in starts.items():
        receipt = data["receipt"]
        if data["required"]:
            if receipt not in guidance:
                missed.append(attempt)
            elif guidance[receipt] > index:
                late.append(attempt)
        elif receipt:
            unnecessary.append(attempt)
        if receipt:
            if receipt in used:
                reused.append(attempt)
            used.add(receipt)
    times = [data.get("at_ms") for _, data in starts.values()]
    origin = rows[0]["evidence"].get("at_ms") if rows else None
    return dict(accepted=len(starts), executed=len(finished), verified=list(finished.values()).count("verified"),
                rejected=sum(r["status"] == "rejected" for r in rows),
                failures=list(finished.values()).count("error"),
                repeated=len(starts)-len({data["input"] for _,data in starts.values()}),
                unresolved=sorted(set(starts)-set(finished)-{r["attempt"] for r in rows if r["status"]=="cancelled"}),
                invalid=any(r["status"] == "invalid" for r in rows),
                first_action_ms=times[0]-origin if origin and times and times[0] else None,
                missed=missed, late=late, unnecessary=unnecessary, reused=reused,
                tokens=None, cost=None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("choose", "summarize", "paired-report", "journal"))
    args = parser.parse_args()
    data = json.load(sys.stdin)
    operations = {"choose": choose, "summarize": summarize, "paired-report": paired_report, "journal": journal_report}
    print(json.dumps(operations[args.operation](data)))


if __name__ == "__main__":
    main()
