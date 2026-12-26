"""Replay private receipts and summarize official grades without model calls."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-25-dory-issue-repair"))
import repair
import retrieve


def sha(data):
    return hashlib.sha256(data).hexdigest()


def prepare(protocol, private):
    prompts = json.loads((private / "eligible-prompts.json").read_text(encoding="utf8"))
    assert sha((private / "eligible-prompts.json").read_bytes()) == protocol["prompts_sha256"]
    metrics = {}
    for mode, arm in protocol["order"]:
        predictions = []
        label = mode + "-" + arm
        for issue in prompts:
            ident = issue["instance_id"]
            group = private / "runs" / (ident + "-" + label)
            marker = json.loads((group / "complete.json").read_text(encoding="utf8"))
            trace = (group / "trace.jsonl").read_bytes()
            work = group / "work" / (ident + "-" + arm)
            patch = (work / "patch.diff").read_bytes()
            assert sha(trace) == marker["trace"] and sha(patch) == marker["patch"]
            replay_issue = issue
            if mode == "retrieval":
                raw = (group / "retrieval.json").read_bytes()
                assert sha(raw) == marker["retrieval"]
                replay_issue = retrieve.augment(issue, json.loads(raw))
            rows = [json.loads(line) for line in trace.decode("utf8").splitlines()]
            history, seen, repeats, errors, feedback = [], set(), 0, 0, 0
            for step, row in enumerate(rows):
                assert row["step"] == step and step < repair.MAX_CALLS
                assert row["packet_sha256"] == repair.fingerprint(repair.prompt(replay_issue, history))
                if row["status"] == "completed":
                    receipt = row["receipt"]
                    assert receipt["dispatch_count"] == 1 and receipt["synthetic"] is False
                    assert receipt["served_model"] == repair.ARMS[arm][1]
                    history.append(row)
                else:
                    assert step == len(rows)-1
                key = json.dumps(row["action"], sort_keys=True)
                repeats += key in seen
                seen.add(key)
                errors += "error" in row["result"]
                feedback += "path_suggestions" in row["result"]
            metrics[ident + "/" + label] = {"calls": len(rows), "repeats": repeats,
                "errors": errors, "suggestions": feedback, "wall_ms": marker["wall_ms"],
                "inference_ms": sum(r["elapsed_ms"] for r in rows),
                "failed_dispatches": sum(r["status"] != "completed" for r in rows),
                "patch_sha256": sha(patch), "empty_patch": not bool(patch.strip())}
            predictions.append({"instance_id": ident, "model_name_or_path": label,
                                "model_patch": patch.decode("utf8")})
        with (private / ("predictions-" + label + ".jsonl")).open("x", encoding="utf8") as f:
            for row in predictions:
                f.write(json.dumps(row) + "\n")
    with (private / "metrics.json").open("x", encoding="utf8") as f:
        json.dump(metrics, f, indent=2)


def summarize(protocol, private):
    metrics = json.loads((private / "metrics.json").read_text(encoding="utf8"))
    totals = {}
    for mode, arm in protocol["order"]:
        label = mode + "-" + arm
        run = "amp-dory-retrieval-" + label + "-v1"
        cases = {}
        for ident in protocol["eligible"]:
            report = private / "logs/run_evaluation" / run / label / ident / "report.json"
            record = json.loads(report.read_text(encoding="utf8"))[ident] if report.exists() else None
            grade = ("unresolved" if record is None and metrics[ident + "/" + label]["empty_patch"] else
                     "grader_error" if record is None else
                     "resolved" if record.get("resolved") else "unresolved")
            cases[ident] = {**metrics[ident + "/" + label], "grade": grade}
        totals[label] = {"cases": cases, "resolved": sum(c["grade"] == "resolved" for c in cases.values()),
            "grader_errors": sum(c["grade"] == "grader_error" for c in cases.values()),
            **{k: sum(c[k] for c in cases.values()) for k in
               ("calls", "repeats", "errors", "suggestions", "wall_ms", "inference_ms", "failed_dispatches")}}
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("operation", choices=("prepare", "summarize"))
    p.add_argument("private", type=Path)
    a = p.parse_args()
    protocol = json.loads((HERE / "protocol.json").read_text(encoding="utf8"))
    globals()[a.operation](protocol, a.private)
