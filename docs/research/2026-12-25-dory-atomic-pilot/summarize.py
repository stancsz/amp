"""Summarize recorded pilot receipts without model calls."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import statistics


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    a = p.parse_args()
    groups = {}
    for trace in sorted(a.run.glob("*-*/trace.jsonl")):
        raw = trace.read_bytes()
        rows = [json.loads(s) for s in raw.decode("utf8").splitlines()]
        actions = [json.dumps(r["action"], sort_keys=True) for r in rows]
        times = [r["elapsed_ms"] for r in rows]
        groups[trace.parent.name] = {
            "trace_sha256": hashlib.sha256(raw).hexdigest(), "calls": len(rows),
            "statuses": dict(collections.Counter(r["status"] for r in rows)),
            "operations": dict(collections.Counter(r["action"].get("op", "invalid") for r in rows)),
            "tool_errors": dict(collections.Counter(r["result"]["error"] for r in rows if "error" in r["result"])),
            "repeated_actions": len(actions) - len(set(actions)),
            "amp_seconds": sum(times) / 1000, "median_call_ms": statistics.median(times),
            "max_call_ms": max(times), "saved_patch": (trace.parent / "patch.diff").exists(),
            "cost_receipt_available": {k: any((r["receipt"] or {}).get(k) is not None for r in rows)
                                       for k in ("confirmed_usd", "estimated_usd", "subscription_units")}}
    print(json.dumps(groups, indent=2))


if __name__ == "__main__":
    main()
