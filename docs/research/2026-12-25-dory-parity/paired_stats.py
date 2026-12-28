"""Conservative paired noninferiority bounds for complete tool-use traces."""
import argparse
from contextlib import redirect_stdout
import io
import math
from pathlib import Path

import tools_eval


def bound(k, n, upper, alpha=0.025):
    if not 0 <= k <= n or n == 0:
        raise ValueError("invalid binomial count")
    if upper and k == n:
        return 1.0
    if not upper and k == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(70):
        p = (lo + hi) / 2
        indices = range(k + 1) if upper else range(k, n + 1)
        tail = sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in indices)
        if (tail > alpha) == upper:
            lo = p
        else:
            hi = p
    return (lo + hi) / 2


def summarize(scores, expected):
    expected = list(expected)
    if set(scores) != {(group, i, arm) for group, i in expected for arm in tools_eval.ARMS}:
        raise ValueError("incomplete or unexpected pairs")
    pairs = [(scores[group, i, "dory"], scores[group, i, "luna"]) for group, i in expected]
    n = len(pairs)
    wins = sum(d and not l for d, l in pairs)
    losses = sum(l and not d for d, l in pairs)
    lower = bound(wins, n, False) - bound(losses, n, True)
    return {"pairs": n, "dory": sum(d for d, _ in pairs), "luna": sum(l for _, l in pairs),
            "dory_only": wins, "luna_only": losses, "difference": (wins - losses) / n,
            "lower_95_conservative": lower, "meets_minus_5pp": lower >= -0.05}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("traces", type=Path, nargs="+")
    p.add_argument("--set", choices=("dev", "heldout"), required=True)
    a = p.parse_args()
    scores = {}
    for path in a.traces:
        with redirect_stdout(io.StringIO()):
            current = tools_eval.replay(path)
        if set(scores) & set(current):
            raise ValueError("duplicate scores")
        scores.update(current)
    cases = tools_eval.DEV if a.set == "dev" else tools_eval.HELDOUT
    print(summarize(scores, [(a.set, i) for i in range(len(cases))]))


if __name__ == "__main__":
    main()
