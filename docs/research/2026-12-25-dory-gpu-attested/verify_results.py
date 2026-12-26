"""Reproduce official summary and verify saved evidence without inference."""
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
private = Path(sys.argv[1])
sys.path.insert(0, str(here.parent / "2026-12-25-dory-issue-confirmation"))
import score_confirmation_v2 as score

def read(path):
    return json.loads(path.read_text(encoding="utf8"))

evidence = read(here / "runtime-evidence.json")
for name, digest in evidence["private_evidence_sha256"].items():
    assert hashlib.sha256((private / name).read_bytes()).hexdigest() == digest, name
actual = score.summarize(here / "protocol.json", private / "prepared/metrics.json",
                         private / "graded")
assert actual == read(here / "results.json")
for arm in ("dory", "luna"):
    official = read(private / (arm + ".amp-dory-gpu-attested-" + arm + "-v1.json"))
    assert official["error_instances"] == actual["arms"][arm]["grader_errors"] == 0
    assert official["resolved_instances"] == actual["arms"][arm]["resolved"]
    assert official["submitted_instances"] == 3
print("Official summaries and evidence hashes verified.")
