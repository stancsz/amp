"""Offline A/B/C accounting. Read one JSON object per completed trial from stdin.

Each trial includes a case id, repeat (1..3), variant, task_class, verified
(boolean from independent QA), elapsed_ms, handoffs, retries and calls.
Each call includes role, model, input_tokens (including cached), cached_tokens,
output_tokens, loaded_files, hooks and billed_usd (null if unknown). Include
all failed attempts, coordinator and reviewer calls. Use [] only for a known
zero-call trial. Controls use separate task classes prefixed with control/.
This reports observations only. It cannot certify blinding or acceptance.
"""
from collections import Counter, defaultdict
from decimal import Decimal
import json
import sys


def count(row, key):
    n = row[key]
    if type(n) is not int or n < 0:
        raise ValueError(key)
    return n


def summarize(rows):
    groups = defaultdict(list)
    seen = set()
    for row in rows:
        variant, task = row["variant"], row["task_class"]
        key = (task, row["case"], count(row, "repeat"), variant)
        if (variant not in ("A", "B", "C") or key in seen or not task or not row["case"]
                or key[2] not in (1, 2, 3) or type(row["verified"]) is not bool
                or not isinstance(row["calls"], list)):
            raise ValueError(f"Invalid or duplicate trial {key}")
        seen.add(key)
        groups[task, variant].append(row)
    if not seen:
        raise ValueError("No observations")
    cases = {(t, c) for t, c, _, _ in seen}
    report = {"minimum_runs_before_controls": 270,
              "non_control_cases": sum(not t.startswith("control/") for t, _ in cases),
              "missing_runs_for_observed_cases": 9 * len(cases) - len(seen), "groups": []}
    for (task, variant), trials in sorted(groups.items()):
        successes = sum(row["verified"] for row in trials)
        totals, files, hooks, roles = Counter(), Counter(), Counter(), Counter()
        models = defaultdict(Counter)
        cost, unknown = Decimal(0), 0
        for row in trials:
            for key in ("elapsed_ms", "handoffs", "retries"):
                totals[key] += count(row, key)
            for call in row["calls"]:
                roles[call["role"]] += 1
                if call["cached_tokens"] > call["input_tokens"]:
                    raise ValueError("Cache exceeds input")
                for field, dest in (("loaded_files", files), ("hooks", hooks)):
                    if not isinstance(call[field], list):
                        raise ValueError(field)
                    dest.update(call[field])
                for key in ("input_tokens", "cached_tokens", "output_tokens"):
                    models[call["model"]][key] += count(call, key)
                if call["billed_usd"] is None:
                    unknown += 1
                else:
                    price = Decimal(str(call["billed_usd"]))
                    if not price.is_finite() or price < 0:
                        raise ValueError("Invalid billed amount")
                    cost += price
        report["groups"].append(dict(task_class=task, variant=variant, runs=len(trials),
            verified=successes, success_rate=successes / len(trials), **totals,
            tokens_by_model=models, calls_by_role=roles, file_reads=files, hooks=hooks,
            unpriced_calls=unknown, billed_usd=None if unknown else str(cost),
            usd_per_verified_success=None if unknown or not successes else str(cost / successes)))
    return report


if __name__ == "__main__":
    print(json.dumps(summarize(json.loads(line, parse_float=Decimal) for line in sys.stdin), indent=2))
