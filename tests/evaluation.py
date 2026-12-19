"""Paired score regression and negative controls."""
import json
import subprocess
from pathlib import Path
import sys
import tempfile

tool = Path(__file__).resolve().parents[1] / "experiments/compare.py"
report = json.loads(subprocess.check_output([sys.executable, tool]))
assert (report["cases"], report["hint_calls"], report["hint_tokens"]) == (40, 4, 2294)
assert report["comparisons"]["retry"]["hint_only"] == ["2"]
assert report["comparisons"]["local"] == dict(hint_only=[], control_only=[], both_pass=38, both_fail=2)
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "matched.jsonl"
    case = dict(case="loss", retry=True, local=True, assisted=False, calls=1, hint_tokens=None)
    path.write_text(json.dumps(case), encoding="utf8")
    report = json.loads(subprocess.check_output([sys.executable, tool, path]))
    assert report["hint_tokens"] is None
    assert report["comparisons"]["local"]["control_only"] == ["loss"]
    for bad in [case, dict(case, local=None, case="bad"), dict(case, calls=2, case="extra")]:
        path.write_text(json.dumps(case) + "\n" + json.dumps(bad), encoding="utf8")
        assert subprocess.run([sys.executable, tool, path], capture_output=True).returncode != 0
print("Retrospective scores, regressions, incomplete and duplicate cases verified.")
