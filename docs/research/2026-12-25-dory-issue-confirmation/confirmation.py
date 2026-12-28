"""Run frozen paired repairs at resumable arm boundaries. Never retry partial arms."""
import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import sys
import time

PILOT = Path(__file__).resolve().parent.parent / "2026-12-25-dory-issue-repair"
sys.path.insert(0, str(PILOT))
import repair


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_protocol(protocol, root, prompts):
    for name, digest in protocol["files"].items():
        if sha((root / name).read_bytes()) != digest:
            raise ValueError("source changed: " + name)
    if sha(prompts.read_bytes()) != protocol["prompts_sha256"]:
        raise ValueError("private prompts changed")
    issues = json.loads(prompts.read_text(encoding="utf8"))
    if [i["instance_id"] for i in issues] != protocol["eligible"]:
        raise ValueError("selection mismatch")
    if any(set(i) != {"instance_id", "repo", "base_commit", "problem_statement"} for i in issues):
        raise ValueError("unexpected prompt fields")
    return issues


def run(protocol_path, prompts, workspace, amp):
    protocol = json.loads(protocol_path.read_text(encoding="utf8"))
    issues = check_protocol(protocol, protocol_path.parent, prompts)
    workspace.mkdir(parents=True, exist_ok=True)
    for issue in issues:
        ident = issue["instance_id"]
        for arm, config in list(repair.ARMS.items()):
            group = workspace / (ident + "-" + arm)
            marker = group / "complete.json"
            if marker.exists():
                saved = json.loads(marker.read_text(encoding="utf8"))
                trace = group / "trace.jsonl"
                patch = group / "work" / (ident + "-" + arm) / "patch.diff"
                if (saved["trace"] != sha(trace.read_bytes()) or saved["patch"] != sha(patch.read_bytes())
                    or not isinstance(saved["wall_ms"], int)):
                    raise ValueError("completed group changed")
                print("verified skip", ident, arm, flush=True)
                continue
            if group.exists():
                raise ValueError("partial group requires investigation: " + ident + "/" + arm)
            group.mkdir()
            one = group / "prompt.json"
            one.write_text(json.dumps([issue]), encoding="utf8")
            repair.IMAGES = {ident: protocol["images"][ident]}
            repair.ARMS = {arm: config}
            started = time.perf_counter()
            repair.run(SimpleNamespace(prompts=one, trace=group / "trace.jsonl",
                                       work=group / "work", amp=amp))
            trace = group / "trace.jsonl"
            patch = group / "work" / (ident + "-" + arm) / "patch.diff"
            wall_ms = round((time.perf_counter() - started) * 1000)
            marker.write_text(json.dumps({"wall_ms": wall_ms, "trace": sha(trace.read_bytes()),
                                          "patch": sha(patch.read_bytes())}), encoding="utf8")
            # Restore the full arm map for the next issue.
            repair.ARMS = {"dory": ("ollama", "dory2:bf16"), "luna": ("codex", "gpt-6-luna")}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for key in ("protocol", "prompts", "workspace", "amp"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if not a.execute:
        p.error("explicit --execute required")
    run(a.protocol, a.prompts, a.workspace, a.amp)


