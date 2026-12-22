"""Sum actual per-response receipts once, grouped by model, thread and turn."""

import json
import sys
from pathlib import Path


def meter(paths):
    seen = set()
    groups = {}
    for path in paths:
        with Path(path).open(encoding="utf8") as f:
            for line in f:
                if "token_usage_record" not in line:
                    continue
                event = json.loads(line)
                if event["type"] != "token_usage_record":
                    continue
                p = event["payload"]
                rid = p["response_id"]
                if not rid:
                    raise ValueError("Missing response id")
                if rid in seen:
                    continue
                seen.add(rid)
                key = (p["model"], p["thread_id"], p["turn_id"])
                g = groups.setdefault(
                    key,
                    dict(
                        model=key[0],
                        thread=key[1],
                        turn=key[2],
                        input_tokens=0,
                        cached_input_tokens=0,
                        output_tokens=0,
                        total_tokens=0,
                    ),
                )
                for k in (
                    "input_tokens",
                    "cached_input_tokens",
                    "output_tokens",
                    "total_tokens",
                ):
                    g[k] += p["usage"][k]
    if not groups:
        raise ValueError("Usage unavailable")
    return list(groups.values())


if __name__ == "__main__":
    print(json.dumps(meter(sys.argv[1:]), indent=2))
