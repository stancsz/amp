"""Read-only verification of the published confirmation scores against local evidence."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import posixpath

import analyze_traces
import report_diagnostics
import score_confirmation_v2 as score
from confirmation import check_protocol, sha
from repair import ARMS, fingerprint, prompt


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify(public, private):
    protocol = read(public / "protocol.json")
    issues = check_protocol(protocol, public, private / "eligible-prompts.json")
    by_id = {i["instance_id"]: i for i in issues}
    calls, missing_paths = 0, 0
    for ident, issue in by_id.items():
        gold = private / "logs/run_evaluation" / protocol["gold_run_id"] / "gold" / ident / "report.json"
        assert sha(gold.read_bytes()) == protocol["gold_control"][ident]["report_sha256"]
        assert read(gold)[ident]["resolved"]
        for arm, (_, model) in ARMS.items():
            group = private / "runs" / (ident + "-" + arm)
            marker = read(group / "complete.json")
            trace = (group / "trace.jsonl").read_bytes()
            patch = group / "work" / group.name / "patch.diff"
            assert marker["trace"] == sha(trace) and marker["patch"] == sha(patch.read_bytes())
            history = []
            for line in trace.decode("utf8").splitlines():
                row = json.loads(line)
                assert row["step"] == len(history)
                assert row["packet_sha256"] == fingerprint(prompt(issue, history))
                receipt = row.get("receipt") or {}
                assert receipt.get("dispatch_count") == 1 and receipt.get("synthetic") is False
                if row["status"] == "completed":
                    assert receipt.get("served_model") == model
                    history.append(row)
                result = row.get("result") or {}
                if arm == "dory" and result.get("error") == "FileNotFoundError":
                    actual = ast.literal_eval(result["detail"].rsplit(": ", 1)[1])
                    requested = posixpath.normpath(posixpath.join("/testbed", row["action"]["path"]))
                    assert actual == requested
                    missing_paths += 1
                calls += 1
            official = private / "logs/run_evaluation" / ("amp-dory-issue-confirm-" + arm + "-v1") / arm / ident / "report.json"
            copied = private / "graded" / arm / ident / "report.json"
            if official.exists():
                assert official.read_bytes() == copied.read_bytes()
    results = score.summarize(public / "protocol.json", private / "prepared/metrics.json", private / "graded")
    assert results == read(public / "results.json")
    assert report_diagnostics.diagnose(results, protocol["eligible"]) == read(public / "diagnostics.json")
    for arm in ARMS:
        official = read(private / (arm + ".amp-dory-issue-confirm-" + arm + "-v1.json"))
        resolved = {i for i in by_id if results["cases"][i + "/" + arm]["grade"] == "resolved"}
        assert resolved == set(official["resolved_ids"])
        assert official["error_instances"] == 0
    return {"pairs": len(by_id), "calls_verified": calls, "matching_missing_paths": missing_paths,
            "resolved": {a: results["arms"][a]["resolved"] for a in ARMS}}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--public", type=Path, required=True)
    p.add_argument("--private", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(verify(a.public, a.private), indent=2))
