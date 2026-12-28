"""Count repeated tool calls without exposing model outputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re


def analyze(paths):
    counts = {}
    seen = {}
    turns = {}
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            arm = row["arm"]
            stats = counts.setdefault(arm, Counter())
            if row.get("status") == "capture_failed":
                stats["infrastructure_failures"] += 1
                continue
            if row.get("phase") == "plan":
                continue
            key = row["id"], arm
            prior = seen.setdefault(key, set())
            prior_turn = turns.setdefault((key, row["turn"]), set())
            source = row["source"].strip()
            match = re.fullmatch(r"```(?:json)?\s*\n(.*?)\n```", source, re.S)
            try:
                action = json.loads(match.group(1) if match else source)
            except ValueError:
                stats["invalid_actions"] += 1
                continue
            if not isinstance(action, dict) or not isinstance(action.get("calls", []), list):
                stats["invalid_actions"] += 1
                continue
            for call in action.get("calls", []):
                fingerprint = json.dumps(call, sort_keys=True, separators=(",", ":"))
                stats["tool_calls"] += 1
                stats["repeated_in_task"] += fingerprint in prior
                stats["repeated_in_turn"] += fingerprint in prior_turn
                prior.add(fingerprint)
                prior_turn.add(fingerprint)
            for result in row["result"]:
                try:
                    value = json.loads(result)
                except (ValueError, TypeError):
                    value = result
                if (isinstance(value, dict) and "error" in value) or (
                        isinstance(value, str) and value.startswith("Error during execution:")):
                    stats["tool_errors"] += 1
    return counts


def main():
    p = argparse.ArgumentParser()
    p.add_argument("traces", type=Path, nargs="+")
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    result = json.dumps(analyze(a.traces), indent=2)
    if a.output:
        with a.output.open("x", encoding="utf-8") as f:
            f.write(result + "\n")
    else:
        print(result)


if __name__ == "__main__":
    main()
