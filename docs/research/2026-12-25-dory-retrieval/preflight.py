"""Check retrieval runtime on isolated base checkouts without model calls."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

HERE = Path(__file__).resolve().parent
private = Path(sys.argv[1])
issues = json.loads((private / "prompts.json").read_text(encoding="utf8"))
images = json.loads((private / "images.json").read_text(encoding="utf8"))["images"]


def docker(*args, data=None):
    return subprocess.run(["docker", *args], input=data, capture_output=True, text=True,
        encoding="utf8", timeout=150, check=True).stdout


results = {}
for issue in issues:
    ident = issue["instance_id"]
    name = "amp-retrieval-preflight-" + uuid.uuid4().hex
    owned = False
    try:
        docker("run", "-d", "--name", name, "--network", "none", "--cap-drop", "ALL",
               "--security-opt", "no-new-privileges", "--pids-limit", "128", "--memory", "4g",
               "--cpus", "2", "--entrypoint", "/bin/bash", images[ident], "-c", "sleep infinity")
        owned = True
        docker("exec", "-w", "/testbed", name, "git", "reset", "--hard", issue["base_commit"])
        assert docker("exec", "-w", "/testbed", name, "git", "rev-parse", "HEAD").strip() == issue["base_commit"]
        docker("cp", str(HERE / "retrieve.py"), name + ":/tmp/amp_retrieve.py")
        start = time.perf_counter()
        raw = docker("exec", "-i", "-w", "/testbed", name, "/opt/miniconda3/envs/testbed/bin/python",
                     "/tmp/amp_retrieve.py", data=json.dumps({"issue": issue["problem_statement"]}))
        elapsed = round((time.perf_counter()-start)*1000)
        rows = json.loads(raw)
        assert len(rows) <= 3 and all(len(r["snippet"]) <= 2800 for r in rows)
        results[ident] = {"elapsed_ms": elapsed, "files": len(rows),
                          "sha256": hashlib.sha256(raw.encode()).hexdigest()}
    finally:
        if owned:
            docker("rm", "-f", name)
with (private / "preflight.json").open("x", encoding="utf8") as f:
    json.dump(results, f, indent=2)
print(json.dumps(results, indent=2))
