"""Run or replay the public synthetic paired AMP decision pilot."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import time

CASES = [
    ("A FIFO queue contains 4, 7, 2. Pop once, push 9, pop once. What remains?", ["2, 9", "7, 9", "9, 2", "4, 9"], "A"),
    ("Tasks X, Y, Z must obey X before Z and Y before X. Which order is valid?", ["X Y Z", "Y X Z", "Z Y X", "Y Z X"], "B"),
    ("A service retries once after a timeout. The first write succeeded but its response was lost. Which safeguard prevents a duplicate write?", ["Longer timeout", "Retry with a new ID", "Reuse an idempotency key checked by the service", "Log the retry locally"], "C"),
    ("A worker processes 18 items in 3 minutes at constant rate. After 5 minutes, 47 items arrive in total. How many remain?", ["12", "15", "17", "19"], "C"),
    ("Python code: x = [1, 2]; y = x; y.append(3); x = x[:1]. What is y?", ["[1]", "[1, 2]", "[1, 3]", "[1, 2, 3]"], "D"),
    ("A graph has edges A-B cost 4, A-C cost 1, C-B cost 2, B-D cost 1, C-D cost 8. Cheapest A to D cost?", ["4", "5", "9", "10"], "A"),
    ("Two independent fair dice are rolled. Probability their sum is 7?", ["1/12", "1/6", "1/4", "1/3"], "B"),
    ("A cache key contains only the filename. Two projects both have config.txt with different contents. Which fix prevents collisions?", ["Increase TTL", "Hash filename alone", "Include project identity and filename in key", "Disable expiration"], "C"),
    ("All glips are red. Some red objects are round. What follows necessarily?", ["Some glips are round", "No glips are round", "All round objects are glips", "None of these conclusions follows"], "D"),
    ("A sorted array is [2, 5, 9, 13, 18]. Binary search for 13 using floor midpoint first checks index 2. Which index is checked next?", ["0", "1", "3", "4"], "C"),
]
ARMS = {"dory": ("ollama", "dory2:bf16"), "luna": ("codex", "gpt-6-luna")}


def packet(case):
    question, options, _ = case
    return {"schema_version": 1, "operation": "decide", "goal": question,
            "payload": {"options": [{"id": chr(65+i), "text": s} for i, s in enumerate(options)], "why": False}}


def summarize(paths):
    rows = [json.loads(line) for path in paths for line in path.read_text(encoding="utf-8").splitlines()]
    seen = set()
    for row in rows:
        i, arm = row["case"], row["arm"]
        if (i, arm) in seen or arm not in ARMS or not 0 <= i < len(CASES):
            raise ValueError("Duplicate or invalid case/arm")
        seen.add((i, arm))
        digest = hashlib.sha256(json.dumps(packet(CASES[i])).encode()).hexdigest()
        if row["packet_sha256"] != digest or row["correct"] != (row["selected"] == CASES[i][2]):
            raise ValueError("Packet or score mismatch")
        receipt = row.get("receipt") or {}
        if row["status"] != "completed" or receipt.get("synthetic") is not False or receipt.get("dispatch_count") != 1 or receipt.get("served_model") != ARMS[arm][1]:
            raise ValueError("Missing or inconsistent completed receipt")
    for arm in ARMS:
        selected = [r for r in rows if r["arm"] == arm]
        correct = sum(r["correct"] for r in selected)
        median = statistics.median(r["elapsed_ms"] for r in selected) if selected else 0
        print(f"{arm}: {correct}/{len(selected)} correct; {sum(r['elapsed_ms'] for r in selected)} ms total; {median:g} ms median")
    paired = {i: {} for i in range(len(CASES))}
    for r in rows:
        paired[r["case"]][r["arm"]] = r["correct"]
    print("paired disagreements:", [i for i, v in paired.items() if len(v) == 2 and len(set(v.values())) > 1])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path, nargs="+")
    p.add_argument("--execute", action="store_true")
    p.add_argument("--amp", type=Path)
    p.add_argument("--work", type=Path)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--stop", type=int, default=len(CASES))
    a = p.parse_args()
    if not a.execute:
        summarize(a.trace)
        return
    if len(a.trace) != 1 or not a.amp or not a.work:
        p.error("--execute requires --amp and --work")
    a.trace = a.trace[0]
    if not 0 <= a.start < a.stop <= len(CASES):
        p.error("invalid case range")
    a.work.mkdir(parents=True, exist_ok=True)
    if a.trace.exists():
        raise SystemExit("Trace exists. Replay it or choose a new task directory.")
    with a.trace.open("x", encoding="utf-8") as out:
        for i in range(a.start, a.stop):
            case = CASES[i]
            request = a.work / f"case-{i}.json"
            request.write_text(json.dumps(packet(case)), encoding="utf-8")
            for arm, (provider, model) in ARMS.items():
                base = [str(a.amp.resolve()), "--request", str(request.resolve()), "--model", model,
                        "--effort", "low", "--timeout-ms", "120000"]
                review = subprocess.run([base[0], "validate", *base[1:], "--review"], check=True, capture_output=True, text=True)
                digest = json.loads(review.stdout)["review_sha256"]
                if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                    raise SystemExit("Invalid review fingerprint")
                marker = a.work / f"{arm}-{i}.once"
                started = time.perf_counter()
                run = subprocess.run([base[0], "run", *base[1:], "--provider", provider,
                                      "--review-sha256", digest, "--once", str(marker.resolve()), "--no-telemetry"],
                                     capture_output=True, text=True)
                elapsed = round((time.perf_counter()-started)*1000)
                try:
                    result = json.loads(run.stdout)
                except json.JSONDecodeError:
                    result = {"status": "invalid_output"}
                selected = result.get("contribution", {}).get("option_id")
                row = {"case": i, "arm": arm, "correct": selected == case[2], "selected": selected,
                       "elapsed_ms": elapsed, "exit_code": run.returncode, "status": result.get("status"),
                       "receipt": result.get("receipt"), "packet_sha256": hashlib.sha256(request.read_bytes()).hexdigest()}
                out.write(json.dumps(row) + "\n")
                out.flush()
                print(i, arm, row["status"], row["correct"], elapsed, flush=True)
                if result.get("status") != "completed":
                    raise SystemExit("Stopped after non-completed request; inspect trace before any new run.")
    summarize([a.trace])


if __name__ == "__main__":
    main()
