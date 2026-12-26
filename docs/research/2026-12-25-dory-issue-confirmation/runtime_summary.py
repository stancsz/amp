"""Aggregate adapter telemetry without retaining generated text."""
import argparse
import json
from pathlib import Path
import statistics


def read(path):
    rows = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        try:
            row = json.loads(line)
            if "elapsed_ms" in row and "usage" in row:
                rows.append(row)
        except ValueError:
            pass
    return rows


def summarize(rows):
    n = len(rows)
    tokens = {k: sum((r["usage"] or {}).get(k, 0) for r in rows)
              for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
    return {"calls": n, "tokens": tokens, "mean_server_ms": statistics.mean(r["elapsed_ms"] for r in rows),
            "mean_tokens_per_call": {k: v / n for k, v in tokens.items()},
            "mean_reasoning_chars": statistics.mean(r.get("reasoning_chars", 0) for r in rows)}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pilot", type=Path, required=True)
    p.add_argument("--confirmation", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps({"pilot": summarize(read(a.pilot)),
                      "confirmation": summarize(read(a.confirmation))}, indent=2))
