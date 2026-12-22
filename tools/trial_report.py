"""Offline audit of an opted-in hook trial. Never export conversation text."""
from collections import Counter, defaultdict
from datetime import datetime
import json
import os
import re
from pathlib import Path


def read_trace(stream):
    for line in stream:
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            if line.endswith(b"\n"):
                raise
            break


def audit(stream, trace, session, since, until):
    events = defaultdict(list)
    for record in trace:
        if record["session_id"] == session:
            events[record["turn_id"], record["tool_use_id"]].append(record)
    counts = Counter()
    builds = Counter()
    seen = set()
    for line in stream:
        if b'"item_completed"' not in line[:200]:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            if not line.endswith(b"\n"):
                break  # a live writer may be appending the last row
            raise
        event = row["payload"]
        if event.get("thread_id") != session or event.get("type") != "item_completed":
            continue
        item = event["item"]
        key = event["turn_id"], item.get("id")
        if key in seen:
            continue
        seen.add(key)
        if not since <= datetime.fromisoformat(row["timestamp"]).timestamp() <= until:
            continue
        entries = [r for r in events.get(key, []) if r["outcome"] == "entry"]
        if item["type"] == "CommandExecution":
            counts["commands"] += 1
            if entries:
                counts["commands_matched"] += 1
        if not entries:
            continue
        counts["matched"] += 1
        counts["duplicates"] += len(entries) - 1
        digest = entries[0]["script"]
        builds[digest[:8] if re.fullmatch("[0-9a-f]{64}", digest) else "unknown"] += 1
        outcomes = {r["outcome"] for r in events[key]}
        if {"advice-pending-verification", "returned"} <= outcomes:
            counts["advice_returned"] += 1
        if not outcomes.intersection({"quiet", "returned", "error"}):
            counts["pending"] += 1
        if "quiet" in outcomes:
            counts["quiet"] += 1
    counts["unmatched_trace_ids"] = sum(
        any(since <= r["at"] <= until for r in events[k]) for k in events.keys() - seen)
    return dict(counts=counts, builds=builds)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", required=True, type=float, help="UTC epoch seconds")
    args = parser.parse_args()
    home = Path(os.environ.get("CODEX_HOME", Path.home()/".codex"))
    trial = home/"amp-luna-trial"
    scope = json.loads((trial/"scope.json").read_bytes())
    with (trial/"events.jsonl").open("rb") as records:
        trace = list(read_trace(records))
    for session in scope["sessions"]:
        from uuid import UUID
        session = str(UUID(session))
        path, = (home/"sessions").glob("*/*/*/rollout-*-" + session + ".jsonl")
        with path.open("rb") as stream:
            print(session[:8], json.dumps(audit(stream, trace, session, args.since, scope["until"])))


if __name__ == "__main__":
    main()

