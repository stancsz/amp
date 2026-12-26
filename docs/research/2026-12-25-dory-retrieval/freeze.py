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
    run = "amp-dory-retrieval-gold-v1"
    report = private / "logs/run_evaluation" / run / "gold" / ident / "report.json"
    record = json.loads(report.read_text(encoding="utf8"))[ident]
    passed = record["resolved"] and record["patch_successfully_applied"]
    controls[ident] = {"passed": passed, "report_sha256": sha(report)}
    if passed:
        eligible.append(ident)
    else:
        controls[ident]["reason"] = "Gold test failed with pytest-rerunfailures localhost name resolution in the network-isolated container."
write(private / "eligible-prompts.json", [i for i in prompts if i["instance_id"] in eligible])
files = {p.name: sha(p) for p in here.glob("*.py")}
for name in ("selection.json", "preflight.json"):
    files[name] = sha(here / name)
for name in ("repair.py", "container_tool.py", "transport.py", "prepare_scores.py"):
    files["../2026-12-25-dory-issue-repair/" + name] = sha(here.parent / "2026-12-25-dory-issue-repair" / name)
order = [["baseline", "dory"], ["retrieval", "dory"], ["retrieval", "luna"], ["baseline", "luna"]]
protocol = {"selection": [i["instance_id"] for i in prompts], "eligible": eligible,
    "controls": controls, "images": images, "files": files, "order": order,
    "runtime": json.loads((private / "runtime.json").read_text(encoding="utf8")),
    "prompts_sha256": sha(private / "eligible-prompts.json"), "limits": {"calls": 24, "timeout_ms": 120000},
    "criterion": "Development only. Compare paired official resolutions, calls, repeats, tool errors and wall time. No parity claim.",
    "scope": "Prior confirmation consumed; no new confirmation authorized by this protocol.",
    "algorithm": "BM25 k1=1.2 b=0.75 over tracked Python files <=128KiB, path tokens weighted 3x, top 3 files with 42-line windows capped at 2800 characters each."}
write(here / "protocol.json", protocol)
