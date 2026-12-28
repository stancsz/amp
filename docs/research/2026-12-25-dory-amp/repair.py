"""Verify public pilot choices independently and allow one Dory repair per failure."""
import argparse
import ast
from collections import deque
import hashlib
import heapq
import itertools
import json
from pathlib import Path
import re
import subprocess
import time

from pilot import ARMS, CASES, packet

FEEDBACK = [
    "Track the queue in FIFO order after each operation.",
    "Check both precedence constraints against the entire ordering.",
    "Consider how the server recognizes a previously completed write.",
    "Compute the processing rate and subtract the processed count from arrivals.",
    "Trace references and mutations separately from slice reassignment.",
    "Compare complete routes, including the final edge.",
    "Count equally likely ordered dice pairs satisfying the sum.",
    "Check whether distinct projects can still share a cache key.",
    "Test whether the two sets must overlap using a counterexample.",
    "Apply the midpoint update to the remaining search interval.",
]


def accepts(i, question, options, candidate):
    """Evaluate the option's content from the problem, without consulting its answer ID."""
    if candidate not in "ABCD" or len(candidate) != 1:
        return False
    text = options[ord(candidate) - 65]
    nums = list(map(int, re.findall(r"\d+", question)))
    if i == 0:
        queue = deque(nums[:3])
        queue.popleft()
        queue.append(nums[3])
        queue.popleft()
        return text == ", ".join(map(str, queue))
    if i == 1:
        order = text.split()
        return len(order) == 3 and set(order) == set("XYZ") and order.index("Y") < order.index("X") < order.index("Z")
    if i == 2:
        return "idempotency key" in text and "checked by the service" in text
    if i == 3:
        count, minutes, elapsed, arrivals = nums
        return int(text) == arrivals - count * elapsed // minutes
    if i == 4:
        source = question.split("Python code: ", 1)[1].split(". What is y?", 1)[0]
        env = {"__builtins__": {}}
        # Source is fixed, public fixture code in pilot.py, never model output.
        exec(source, env)
        return ast.literal_eval(text) == env["y"]
    if i == 5:
        edges = re.findall(r"([A-D])-([A-D]) cost (\d+)", question)
        graph = {}
        for a, b, cost in edges:
            graph.setdefault(a, []).append((b, int(cost)))
            graph.setdefault(b, []).append((a, int(cost)))
        heap = [(0, "A")]
        visited = set()
        while heap:
            cost, node = heapq.heappop(heap)
            if node == "D":
                return int(text) == cost
            if node in visited:
                continue
            visited.add(node)
            for neighbor, weight in graph[node]:
                heapq.heappush(heap, (cost + weight, neighbor))
        return False
    if i == 6:
        fraction = sum(a + b == 7 for a, b in itertools.product(range(1, 7), repeat=2))
        from fractions import Fraction
        return Fraction(text) == Fraction(fraction, 36)
    if i == 7:
        return "project identity" in text and "filename" in text
    if i == 8:
        # A finite counterexample disproves each universal inference.
        universe = set(range(3))
        possible = [set(x for x in universe if mask & (1 << x)) for mask in range(8)]
        worlds = [(g, r, o) for g in possible for r in possible for o in possible
                  if g <= r and r & o]
        claims = {
            "Some glips are round": lambda g, r, o: bool(g & o),
            "No glips are round": lambda g, r, o: not (g & o),
            "All round objects are glips": lambda g, r, o: o <= g,
        }
        if text == "None of these conclusions follows":
            return all(not all(test(*w) for w in worlds) for test in claims.values())
        return all(claims[text](*w) for w in worlds)
    if i == 9:
        array = ast.literal_eval(re.search(r"\[[^]]+\]", question).group())
        target = int(re.search(r"for (\d+)", question).group(1))
        mid = (len(array) - 1) // 2
        next_mid = (mid + 1 + len(array) - 1) // 2 if array[mid] < target else (mid - 1) // 2
        return int(text) == next_mid
    raise ValueError("Unknown case")


def valid(i, choice):
    question, options, _ = CASES[i]
    return accepts(i, question, options, choice or "")


def load_baseline(paths):
    rows = [json.loads(line) for path in paths for line in path.read_text(encoding="utf-8").splitlines()]
    dory_rows = [r for r in rows if r["arm"] == "dory"]
    baseline = {r["case"]: r for r in dory_rows}
    if set(baseline) != set(range(len(CASES))) or len(dory_rows) != len(CASES):
        raise ValueError("Expected one Dory row per case")
    for i, row in baseline.items():
        if valid(i, row["selected"]) != row["correct"]:
            raise ValueError(f"Independent verifier disagrees on case {i}")
    return baseline


def repair_packet(i, previous):
    p = packet(CASES[i])
    p["evidence"] = [f"Previous selection {previous} failed an independent check. {FEEDBACK[i]}"]
    return p


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", type=Path, nargs="+", required=True)
    p.add_argument("--trace", type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--amp", type=Path)
    p.add_argument("--work", type=Path)
    a = p.parse_args()
    baseline = load_baseline(a.baseline)
    failed = [i for i in sorted(baseline) if not valid(i, baseline[i]["selected"])]
    if not a.execute:
        rows = [json.loads(line) for line in a.trace.read_text(encoding="utf-8").splitlines()]
        if [r["case"] for r in rows] != failed:
            raise ValueError("Expected exactly one repair for each failed case")
        for r in rows:
            i = r["case"]
            digest = hashlib.sha256(json.dumps(repair_packet(i, baseline[i]["selected"])).encode()).hexdigest()
            receipt = r["receipt"] or {}
            if r["packet_sha256"] != digest or r["correct"] != valid(i, r["selected"]) or receipt.get("dispatch_count") != 1 or receipt.get("served_model") != "dory2:bf16":
                raise ValueError("Repair evidence mismatch")
        recovered = sum(r["correct"] for r in rows)
        print(f"Recovered {recovered}/{len(failed)} failures, final {len(CASES)-len(failed)+recovered}/{len(CASES)}")
        print(f"Repair latency {sum(r['elapsed_ms'] for r in rows)} ms")
        return
    if not a.amp or not a.work:
        p.error("--execute requires --amp and --work")
    a.work.mkdir(parents=True, exist_ok=True)
    with a.trace.open("x", encoding="utf-8") as out:
        for i in failed:
            request = a.work / f"repair-{i}.json"
            request.write_text(json.dumps(repair_packet(i, baseline[i]["selected"])), encoding="utf-8")
            base = [str(a.amp.resolve()), "--request", str(request.resolve()), "--model", "dory2:bf16",
                    "--effort", "low", "--timeout-ms", "120000"]
            review = subprocess.run([base[0], "validate", *base[1:], "--review"], check=True, capture_output=True, text=True)
            digest = json.loads(review.stdout)["review_sha256"]
            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("Invalid review fingerprint")
            started = time.perf_counter()
            run = subprocess.run([base[0], "run", *base[1:], "--provider", "ollama", "--review-sha256", digest,
                                  "--once", str((a.work / f"repair-{i}.once").resolve()), "--no-telemetry"],
                                 capture_output=True, text=True)
            elapsed = round((time.perf_counter() - started) * 1000)
            result = json.loads(run.stdout)
            choice = result.get("contribution", {}).get("option_id")
            row = dict(case=i, selected=choice, correct=valid(i, choice), elapsed_ms=elapsed,
                       status=result.get("status"), exit_code=run.returncode, receipt=result.get("receipt"),
                       packet_sha256=hashlib.sha256(request.read_bytes()).hexdigest())
            out.write(json.dumps(row) + "\n")
            out.flush()
            print(i, row["status"], row["correct"], elapsed, flush=True)
            if result.get("status") != "completed":
                raise SystemExit("Stopped after failed dispatch")


if __name__ == "__main__":
    main()
