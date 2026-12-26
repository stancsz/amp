"""Offline counterfactual read routing. Does not dispatch models or execute repairs."""
import argparse
from collections import Counter
import difflib
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import uuid

HERE = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(request, files):
    if not isinstance(request, str) or not request or len(request) > 400:
        return None
    p = PurePosixPath(request)
    if p.is_absolute() or ".." in p.parts or ".git" in p.parts or "\\" in request:
        return None
    if str(p) != request or request in files or not p.suffix:
        return None
    matches = []
    for name in files:
        q = PurePosixPath(name)
        if q.parent != p.parent or q.suffix != p.suffix:
            continue
        ratio = difflib.SequenceMatcher(None, p.name, q.name).ratio()
        if ratio >= .75 and max(len(p.name), len(q.name)) <= 3 + min(len(p.name), len(q.name)):
            matches.append(name)
    return matches[0] if len(matches) == 1 else None


def route(action, result, files):
    if action.get("op") != "read" or result.get("error") != "FileNotFoundError":
        return None
    return canonical(action.get("path"), files)


def inventory(image, commit):
    name = "amp-read-inventory-" + uuid.uuid4().hex
    subprocess.run(["docker", "create", "--name", name, "--network", "none", "--cap-drop", "ALL",
                    "--security-opt", "no-new-privileges", "--entrypoint", "/bin/bash", image,
                    "-c", "sleep 300"], check=True, capture_output=True)
    try:
        subprocess.run(["docker", "start", name], check=True, capture_output=True)
        def git(*args):
            return subprocess.check_output(["docker", "exec", "-w", "/testbed", name, "git", *args])
        git("reset", "--hard", commit)
        assert git("rev-parse", "HEAD").decode().strip() == commit
        return sorted(s for s in git("ls-files", "-z").decode().split("\0") if s)
    finally:
        subprocess.run(["docker", "rm", "-f", name], check=True, capture_output=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("private", type=Path)
    p.add_argument("--collect", action="store_true")
    a = p.parse_args()
    output = {}
    for study, folder in [("gpu-attested", "gpu-attested"), ("path-feedback", "path-feedback")]:
        root = a.private / folder
        protocol = json.loads((HERE.parent / ("2026-12-25-dory-" + study) / "protocol.json").read_text())
        prompts = json.loads((root / ("prompts.json" if study == "gpu-attested" else "eligible-prompts.json")).read_text())
        for issue in prompts:
            ident = issue["instance_id"]
            if ident not in protocol["eligible"]:
                continue
            inv = root / (ident + "-base-inventory.json")
            if a.collect:
                files = inventory(protocol["images"][ident], issue["base_commit"])
                with inv.open("x", encoding="utf8") as f:
                    json.dump({"commit": issue["base_commit"], "files": files}, f)
            raw = inv.read_bytes()
            inv_data = json.loads(raw)
            assert inv_data["commit"] == issue["base_commit"]
            files = set(inv_data["files"])
            labels = ["dory", "luna"] if study == "gpu-attested" else [
                "baseline-dory", "baseline-luna", "feedback-dory", "feedback-luna"]
            for label in labels:
                trace = root / "runs" / (ident + "-" + label) / "trace.jsonl"
                rows = [json.loads(line) for line in trace.read_text(encoding="utf8").splitlines()]
                counts = Counter()
                corrections = []
                for row in rows:
                    action, result = row["action"], row["result"]
                    if action.get("op") != "read" or result.get("error") != "FileNotFoundError":
                        continue
                    counts["missing_reads"] += 1
                    path = action.get("path")
                    target = route(action, result, files)
                    if target:
                        counts["routed"] += 1
                        corrections.append({"step": row["step"], "requested": path, "candidate": target})
                    else:
                        counts["unresolved"] += 1
                output[study + "/" + ident + "/" + label] = {
                    "trace_sha256": digest(trace.read_bytes()), "inventory_sha256": digest(raw),
                    "counts": dict(counts), "routes": corrections}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
