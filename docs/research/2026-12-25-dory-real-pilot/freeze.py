"""Freeze screened public development cases before the single authorized run."""
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    return json.loads(p.read_text(encoding="utf8"))
issues = read(root / "prompts.json")
ids = [r["instance_id"] for r in issues]
reports = root / "logs/run_evaluation/amp-dory-real-gold-v1/gold"
controls = {}
for ident in ids:
    report = reports / ident / "report.json"
    record = read(report)[ident]
    if not record["resolved"] or not record["patch_successfully_applied"]:
        raise ValueError("gold control failed")
    controls[ident] = sha(report)
files = ["select_cases.py", "freeze.py", "adapter.py", "run_pilot.py", "bound_grade.py", "images.json",
         "../2026-12-25-dory-issue-repair/repair.py",
         "../2026-12-25-dory-issue-repair/container_tool.py",
         "../2026-12-25-dory-issue-confirmation/grade_confirmation.py"]
(here / "images.json").write_bytes((root / "images.json").read_bytes())
protocol = {"eligible": ids, "limits": {"calls": 24, "timeout_ms": 120000},
            "prompts_sha256": sha(root / "prompts.json"), "images": read(root / "images.json"),
            "gold_controls": controls, "files": {f: sha(here / f) for f in files},
            "scope": "Three fresh development cases only. No retries or confirmation."}
with (here / "protocol.json").open("x", encoding="utf8") as f:
    json.dump(protocol, f, indent=2)
print("Frozen", ids)
