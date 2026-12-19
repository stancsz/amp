"""Offline R3/R4 paired replay. No network or generated code execution."""
import hashlib
import json
import random
from pathlib import Path

root = Path(__file__).parent
rows = json.loads((root / "records.json").read_text())
routes = json.loads((root / "route.json").read_text())
assert [r["id"] for r in rows] == list(range(1, 17))
assert len({r["url"] for r in rows}) == 16
for r in rows:
    i = r["id"]
    calls = r["calls"]
    r["risk"] = int(calls["p"]["answer"].splitlines()[0])
    assert 0 <= r["risk"] <= 100
    for k in "dplchbfwjv":
        a = calls[k]
        expected = ("gpt-6.3-astra", "low") if k in "chfj" else ("gpt-6-luna", "medium")
        assert (a["model"], a["effort"]) == expected
        assert a["input"] > 0 and a["output"] > 0
        r[k] = a["input"] + a["output"]
    assert calls["d"]["sha256"] == calls["c"]["sha256"] == hashlib.sha256(r["task"].encode()).hexdigest()
    packet = " ".join(calls["p"]["answer"].splitlines()[1:])[:360]
    prefix = "Answer this review question with one correction or PASS. Max 25 words.\n"
    full = r["task"] + "\nDraft: " + calls["d"]["answer"] + "\nReview question: "
    for k, text in [("h", packet), ("f", full + packet)]:
        assert calls[k]["sha256"] == hashlib.sha256((prefix + text).encode()).hexdigest()
    for judge, seed in [("j", 93), ("v", 812)]:
        order = random.Random(seed + i).sample("lbcw", 4)
        scores = json.loads(calls[judge]["answer"].strip().removeprefix("```json").strip("`"))
        assert len(scores) == 4
        for arm, s in zip(order, scores):
            assert len(s) == 4 and all(type(x) is int and 0 <= x <= m for x, m in zip(s, [4,3,2,1]))
            r[judge + arm] = sum(s)
for group, order in zip([rows[:8], rows[8:]], routes, strict=True):
    assert order == [r["id"] for r in sorted(group, key=lambda r: (-r["risk"], r["id"]))]
print("Actual tokens by stage", {k:sum(r[k] for r in rows) for k in "dplchbfwjv"})
for name, group in [("All", rows), ("Product", rows[:8]), ("Engineering", rows[8:])]:
    print(name, "Luna, compact, full review, direct by judge",
          [sum(r[k] for r in group) for k in "jl jb jw jc vl vb vw vc".split()])
    print("k, compact tokens, share, Astra grade, ratio, Luna grade, ratio")
    for k in range(9):
        ids = set(routes[0][:k] + routes[1][:k])
        cost = sum(r["h"] for r in group if r["id"] in ids)
        stats = []
        for j in "jv":
            points = sum(r[j + ("b" if r["id"] in ids else "l")] for r in group)
            stats.extend([points, round(100 * points / sum(r[j+"c"] for r in group), 2)])
        print(k, cost, round(100 * cost / sum(r["c"] for r in group), 2), *stats)

from itertools import combinations
for k in (4, 2):
    chosen = set(routes[0][:k] + routes[1][:k])
    print("Per domain", k)
    for j in "jv":
        def gain(ids):
            return sum(r[j+"b"] - r[j+"l"] for r in rows if r["id"] in ids)
        observed = gain(chosen)
        alternatives = [gain(a+b) for a in combinations(range(1,9),k)
                        for b in combinations(range(9,17),k)]
        print(j, "lift, mean random, fraction random >= observed", observed,
              sum(alternatives)/len(alternatives),
              sum(x >= observed for x in alternatives)/len(alternatives))
        rng = random.Random(512)
        ratios = []
        for _ in range(10000):
            sample = rng.choices(rows[:8], k=8) + rng.choices(rows[8:], k=8)
            ratios.append(sum(r[j+("b" if r["id"] in chosen else "l")] for r in sample)
                          / sum(r[j+"c"] for r in sample))
        ratios.sort()
        print("Fixed assignment descriptive interval", ratios[250], ratios[9749])
for j in "jv":
    print(j, "all four tied", sum(len({r[j+k] for k in "lbwc"}) == 1 for r in rows))
for arm in "lbcw":
    print(arm, "within 160 whitespace words", sum(len(r["calls"][arm]["answer"].split())<=160 for r in rows))
for k in (2, 4, 8):
    subset = [r for r in rows if r["id"] in routes[0][:k] + routes[1][:k]]
    print("k", k, "insufficient, pass, input, output per review mode")
    for arm in "hf":
        answers = [r["calls"][arm]["answer"].strip().upper() for r in subset]
        print(arm, sum(a.startswith("INSUFFICIENT") for a in answers),
              sum(a.startswith("PASS") for a in answers),
              *[sum(r["calls"][arm][t] for r in subset) for t in ("input","output")])
    print("Luna tokens including packet and chosen revision",
          sum(r["d"]+r["p"]+(r["b"] if r in subset else r["l"]) for r in rows))
print("Task, risk, compact tokens, primary and secondary compact lift")
for r in rows:
    print(r["id"], r["risk"], r["h"], r["jb"]-r["jl"], r["vb"]-r["vl"])
