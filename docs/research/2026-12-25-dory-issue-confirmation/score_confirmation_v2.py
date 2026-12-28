"""Verify completed confirmation traces, prepare private grades, and summarize."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics
import sys

PILOT = Path(__file__).resolve().parent.parent / "2026-12-25-dory-issue-repair"
sys.path.insert(0, str(PILOT))
import repair
import prepare_scores
import summarize_scores
from confirmation import check_protocol, sha


def binomial_probability(n, p, start, stop):
    return sum(math.comb(n, k) * p**k * (1-p)**(n-k) for k in range(start, stop+1))


def lower(n, k, alpha=.025):
    if not k:
        return 0.0
    lo, hi = 0., 1.
    for _ in range(70):
        mid = (lo + hi) / 2
        if binomial_probability(n, mid, k, n) < alpha:
            lo = mid
        else:
            hi = mid
    return lo


def upper(n, k, alpha=.025):
    if k == n:
        return 1.0
    lo, hi = 0., 1.
    for _ in range(70):
        mid = (lo + hi) / 2
        if binomial_probability(n, mid, 0, k) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def paired_quality(cases, ids):
    n = len(ids)
    if not n:
        return {"pairs": 0, "difference": None, "lower_95": None, "noninferior": False}
    d = sum(cases[i + "/dory"]["grade"] == "resolved" and
            cases[i + "/luna"]["grade"] != "resolved" for i in ids)
    l = sum(cases[i + "/luna"]["grade"] == "resolved" and
            cases[i + "/dory"]["grade"] != "resolved" for i in ids)
    bound = lower(n, d) - upper(n, l)
    return {"pairs": n, "dory_only": d, "luna_only": l, "difference": (d-l)/n,
            "lower_95": bound, "noninferior": bound >= -.05}


def prepare(protocol_path, prompts, workspace, output):
    protocol = json.loads(protocol_path.read_text(encoding="utf8"))
    check_protocol(protocol, protocol_path.parent, prompts)
    output.mkdir(exist_ok=False, parents=True)
    work = output / "work"
    work.mkdir()
    walls = {}
    trace = output / "trace.jsonl"
    with trace.open("xb") as dst:
        for ident in protocol["eligible"]:
            for arm in repair.ARMS:
                group = workspace / (ident + "-" + arm)
                marker = json.loads((group / "complete.json").read_text(encoding="utf8"))
                raw = (group / "trace.jsonl").read_bytes()
                src = group / "work" / (ident + "-" + arm)
                patch = (src / "patch.diff").read_bytes()
                if marker["trace"] != sha(raw) or marker["patch"] != sha(patch):
                    raise ValueError("group receipt mismatch")
                walls[ident + "/" + arm] = marker["wall_ms"]
                dst.write(raw)
                shutil.copytree(src, work / src.name)
    repair.IMAGES = {i: protocol["images"][i] for i in protocol["eligible"]}
    metrics = prepare_scores.prepare(prompts, trace, work, output / "predictions")
    for key, wall in walls.items():
        metrics[key]["wall_ms"] = wall
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf8")


def summarize(protocol_path, metrics_path, logs):
    protocol = json.loads(protocol_path.read_text(encoding="utf8"))
    metrics = json.loads(metrics_path.read_text(encoding="utf-8-sig"))
    results = summarize_scores.summarize(metrics, logs)
    cases = results["cases"]
    ids = protocol["eligible"]
    if set(cases) != {i + "/" + a for i in ids for a in repair.ARMS}:
        raise ValueError("incomplete paired results")
    complete = [i for i in ids if all(cases[i + "/" + a]["grade"] != "grader_error" for a in repair.ARMS)]
    times = {a: [cases[i + "/" + a]["elapsed_ms"] for i in ids] for a in repair.ARMS}
    results["paired_end_to_end"] = paired_quality(cases, ids)
    results["paired_grade_complete"] = paired_quality(cases, complete)
    results["grader_incomplete_ids"] = [i for i in ids if i not in complete]
    results["latency"] = {"median_ms": {a: statistics.median(v) if v else None for a, v in times.items()},
        "total_ratio_dory_over_luna": sum(times["dory"]) / sum(times["luna"]) if sum(times["luna"]) else None,
        "full_task_total_ms": {a: sum(cases[i + "/" + a]["wall_ms"] for i in ids) for a in repair.ARMS},
        "paired_median_difference_ms": statistics.median([d-l for d,l in zip(times["dory"], times["luna"])]) if ids else None}
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("prepare", "summarize"))
    for k in ("protocol", "prompts", "workspace", "output", "metrics", "logs"):
        p.add_argument("--" + k, type=Path)
    a = p.parse_args()
    if a.mode == "prepare":
        prepare(a.protocol, a.prompts, a.workspace, a.output)
    else:
        print(json.dumps(summarize(a.protocol, a.metrics, a.logs), indent=2))


