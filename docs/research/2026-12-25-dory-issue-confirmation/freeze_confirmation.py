"""Lock confirmation after isolated gold controls and before any model inference."""
import argparse
import hashlib
import json
import os
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(screen_path, private):
    screen = json.loads(screen_path.read_text(encoding="utf8"))
    root = screen_path.parent
    for name, digest in screen["files"].items():
        if sha(root / name) != digest:
            raise ValueError("screening source changed: " + name)
    decisions = json.loads((private / "screen-decisions.json").read_text(encoding="utf8"))
    if set(decisions) != set(screen["selected"]):
        raise ValueError("incomplete screening decisions")
    reports = private / "logs/run_evaluation" / screen["gold_run_id"] / "gold"
    audit, eligible = {}, []
    for ident in screen["selected"]:
        report = reports / ident / "report.json"
        decision = decisions[ident]
        if report.exists():
            record = json.loads(report.read_text(encoding="utf8"))[ident]
            resolved = bool(record.get("resolved") and record.get("patch_successfully_applied"))
            digest = sha(report)
        else:
            resolved, digest = False, None
        if resolved and decision != "include":
            raise ValueError("resolved control excluded: " + ident)
        if not resolved and (not isinstance(decision, str) or not decision.startswith("exclude: ")):
            raise ValueError("unverified control included: " + ident)
        if resolved:
            eligible.append(ident)
        audit[ident] = {"resolved": resolved, "report_sha256": digest, "decision": decision}
    if not eligible:
        raise ValueError("no eligible controls")
    original = json.loads((private / "prompts.json").read_text(encoding="utf8"))
    if [r["instance_id"] for r in original] != screen["selected"]:
        raise ValueError("original selection changed")
    prompts = private / "eligible-prompts.json"
    with prompts.open("x", encoding="utf8") as f:
        json.dump([r for r in original if r["instance_id"] in eligible], f)
    files = dict(screen["files"])
    for f in (screen_path, Path(__file__).resolve()):
        files[os.path.relpath(f, root).replace("\\", "/")] = sha(f)
    protocol = {**screen, "files": files, "eligible": eligible, "gold_control": audit,
                "prompts_sha256": sha(prompts), "runtime": json.loads((private / "runtime.json").read_text(encoding="utf8"))}
    with (root / "protocol.json").open("x", encoding="utf8") as f:
        json.dump(protocol, f, indent=2)
        f.write("\n")
    return eligible


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--screen", type=Path, required=True)
    p.add_argument("--private", type=Path, required=True)
    a = p.parse_args()
    print("Eligible", len(freeze(a.screen, a.private)))


