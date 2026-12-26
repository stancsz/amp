"""Lock controls, selection and source before any model dispatch."""
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
private = Path(sys.argv[1])
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(path, obj):
    with path.open("x", encoding="utf8") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")

prompts = json.loads((private / "prompts.json").read_text(encoding="utf8"))
images = json.loads((private / "images.json").read_text(encoding="utf8"))["images"]
controls, eligible = {}, []
for issue in prompts:
    ident = issue["instance_id"]
    run = "amp-dory-path-gold-pytest-v2" if ident == "pytest-dev__pytest-5262" else "amp-dory-path-gold-v1"
    report = private / "logs/run_evaluation" / run / "gold" / ident / "report.json"
    record = json.loads(report.read_text(encoding="utf8"))[ident]
    passed = record["resolved"] and record["patch_successfully_applied"]
    controls[ident] = {"passed": passed, "report_sha256": sha(report)}
    if passed:
        eligible.append(ident)
    elif ident == "psf__requests-1724":
        controls[ident]["reason"] = "Gold unresolved with network disabled; test output contains connection errors."
    else:
        raise ValueError("unexpected failed control")
write(private / "eligible-prompts.json", [i for i in prompts if i["instance_id"] in eligible])
files = {p.name: sha(p) for p in here.glob("*.py")}
for name in ("repair.py", "container_tool.py", "transport.py", "prepare_scores.py"):
    files["../2026-12-25-dory-issue-repair/" + name] = sha(here.parent / "2026-12-25-dory-issue-repair" / name)
order = [["baseline", "dory"], ["feedback", "dory"], ["feedback", "luna"], ["baseline", "luna"]]
protocol = {"selection": [i["instance_id"] for i in prompts], "eligible": eligible,
    "controls": controls, "images": images, "files": files, "order": order,
    "runtime": json.loads((private / "runtime.json").read_text(encoding="utf8")),
    "prompts_sha256": sha(private / "eligible-prompts.json"), "limits": {"calls": 24, "timeout_ms": 120000},
    "criterion": "Development only. Compare paired official resolutions, calls, repeats, tool errors and wall time. No parity claim.",
    "scope": "Prior confirmation consumed; no new confirmation authorized by this protocol."}
write(here / "protocol.json", protocol)
