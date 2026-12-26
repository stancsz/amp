"""Frozen matched baseline and path-feedback runs. Never retry a partial arm."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-25-dory-issue-repair"))
import repair


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(protocol_path, private, amp):
    protocol = json.loads(protocol_path.read_text(encoding="utf8"))
    for name, digest in protocol["files"].items():
        if sha((HERE / name).read_bytes()) != digest:
            raise ValueError("source changed: " + name)
    prompts = private / "eligible-prompts.json"
    if sha(prompts.read_bytes()) != protocol["prompts_sha256"]:
        raise ValueError("prompt changed")
    issues = json.loads(prompts.read_text(encoding="utf8"))
    if [i["instance_id"] for i in issues] != protocol["eligible"]:
        raise ValueError("selection changed")
    original_docker = repair.docker
    original_tool = repair.TOOL
    original_arms = dict(repair.ARMS)
    for issue in issues:
        ident = issue["instance_id"]
        for mode, arm in protocol["order"]:
            group = private / "runs" / (ident + "-" + mode + "-" + arm)
            marker = group / "complete.json"
            if marker.exists():
                record = json.loads(marker.read_text(encoding="utf8"))
                patch = group / "work" / (ident + "-" + arm) / "patch.diff"
                if record["trace"] != sha((group / "trace.jsonl").read_bytes()) or record["patch"] != sha(patch.read_bytes()):
                    raise ValueError("completed arm changed")
                print("verified skip", ident, mode, arm, flush=True)
                continue
            group.mkdir(parents=True, exist_ok=False)
            one = group / "prompt.json"
            one.write_text(json.dumps([issue]), encoding="utf8")

            def docker(*args, **kwargs):
                result = original_docker(*args, **kwargs)
                if mode == "feedback" and args[:2] == ("cp", str(original_tool.resolve())):
                    target = args[2].split(":", 1)[0]
                    original_docker("cp", str(original_tool.resolve()), target + ":/tmp/container_tool.py")
                    original_docker("cp", str((HERE / "path_tool.py").resolve()), args[2])
                return result

            repair.docker = docker
            repair.IMAGES = {ident: protocol["images"][ident]}
            repair.ARMS = {arm: original_arms[arm]}
            start = time.perf_counter()
            repair.run(SimpleNamespace(prompts=one, trace=group / "trace.jsonl", work=group / "work", amp=amp))
            patch = group / "work" / (ident + "-" + arm) / "patch.diff"
            marker.write_text(json.dumps({"wall_ms": round((time.perf_counter()-start)*1000),
                "trace": sha((group / "trace.jsonl").read_bytes()), "patch": sha(patch.read_bytes())}), encoding="utf8")
            repair.docker = original_docker
            repair.ARMS = original_arms


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("protocol", "private", "amp"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if not a.execute:
        p.error("explicit --execute required")
    run(a.protocol, a.private, a.amp)
