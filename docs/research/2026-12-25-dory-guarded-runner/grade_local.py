"""Grade only a complete, identity-bound local Dory research run."""
import argparse
from datetime import datetime, timezone
import os
import json
from pathlib import Path
import subprocess
import sys

PILOT = Path(__file__).resolve().parents[1] / "2026-12-25-dory-real-pilot"
sys.path.insert(0, str(PILOT))
import bound_grade as gate


def validate(root):
    manifest = gate.read(root / "manifest.json")
    protocol = gate.read(PILOT / "protocol.json")
    if (manifest["cases"] != protocol["eligible"] or manifest["calls_per_arm"] != 24
            or manifest["protocol_sha256"] != gate.sha(PILOT / "protocol.json")
            or manifest["prompts_sha256"] != protocol["prompts_sha256"]
            or gate.sha(root / "prompts.json") != protocol["prompts_sha256"]):
        raise ValueError("protocol mismatch")
    for name, digest in protocol["files"].items():
        if gate.sha(PILOT / name) != digest:
            raise ValueError("frozen source mismatch")
    if gate.read(root / "images.json") != gate.read(PILOT / "images.json"):
        raise ValueError("image mismatch")
    dataset = (root / manifest["dataset"]["path"]).resolve()
    if not dataset.is_relative_to(root) or gate.sha(dataset) != manifest["dataset"]["sha256"]:
        raise ValueError("dataset mismatch")
    groups = manifest["groups"]
    if len(groups) != len(manifest["cases"]) or {(g["case"], g["arm"]) for g in groups} != {
            (case, "dory") for case in manifest["cases"]}:
        raise ValueError("incomplete local run")
    patches = {g["case"]: gate.validate_group(manifest, g, root, datetime.now(timezone.utc))
               for g in groups}
    predictions = [json.loads(line) for line in
                   (root / "dory.predictions").read_text(encoding="utf8").splitlines()]
    if [r["instance_id"] for r in predictions] != manifest["cases"]:
        raise ValueError("prediction selection mismatch")
    for row in predictions:
        if row["model_name_or_path"] != "dory" or row["model_patch"].encode() != patches[row["instance_id"]].read_bytes():
            raise ValueError("prediction patch mismatch")
    return manifest, dataset


def validate_saved(root):
    protocol = gate.read(PILOT / "protocol.json")
    for name, digest in protocol["files"].items():
        if gate.sha(PILOT / name) != digest:
            raise ValueError("frozen source mismatch")
    if gate.sha(root / "prompts.json") != protocol["prompts_sha256"]:
        raise ValueError("prompt mismatch")
    if gate.read(root / "images.json") != gate.read(PILOT / "images.json"):
        raise ValueError("image mismatch")
    case = protocol["eligible"][0]
    folder = root / (case + "-dory")
    att = gate.read(folder / "attestation.json")
    capture = gate.read(folder / "capture.json")
    def ref(name):
        path = folder / name
        return {"path": str(path.relative_to(root)), "sha256": gate.sha(path)}
    group = {"run_id": att["run_id"], "case": case, "arm": "dory",
             "started": min(r["captured_at"] for r in capture["receipts"]),
             "ended": att["captured_at"], "trace": ref("trace.jsonl"),
             "patch": ref("patch.diff"), "attestation": ref("attestation.json")}
    manifest = {"run_id": att["run_id"], "cases": protocol["eligible"],
                "started": group["started"], "ended": group["ended"], "groups": [group]}
    patch = gate.validate_group(manifest, group, root, datetime.now(timezone.utc))
    dataset = root / "grader-dataset.json"
    original = gate.read(root / "prompts.json")
    rows = gate.read(dataset)
    if len(rows) != len(original) or any(any(r[k] != p[k] for k in
            ("instance_id", "repo", "base_commit", "problem_statement")) for r, p in zip(rows, original)):
        raise ValueError("dataset mismatch")
    return manifest, dataset, patch


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--private", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--execute-grading", action="store_true")
    p.add_argument("--saved-only", action="store_true")
    a = p.parse_args()
    root = a.private.resolve()
    if a.saved_only:
        manifest, dataset, patch = validate_saved(root)
    else:
        manifest, dataset = validate(root)
    if not a.execute_grading:
        print("Validated", len(manifest["groups"]), "local groups")
        return
    output = a.output.resolve()
    output.mkdir(exist_ok=False, parents=True)
    if a.saved_only:
        prediction = output / "dory.jsonl"
        with prediction.open("x", encoding="utf8") as f:
            f.write(json.dumps({"instance_id": manifest["cases"][0], "model_name_or_path": "dory",
                                "model_patch": patch.read_bytes().decode("utf8")}) + "\n")
    else:
        prediction = root / "dory.predictions"
    env = dict(os.environ, AMP_SWE_IMAGES=str(PILOT / "images.json"), PYTHONUTF8="1",
               PYTHONIOENCODING="utf-8")
    subprocess.run([sys.executable, str(gate.GRADER), "--predictions_path", str(prediction),
        "--run_id", manifest["run_id"] + "-guarded", "--dataset_name", str(dataset),
        "--split", "test", "--max_workers", "1"], cwd=output, env=env, check=True)


if __name__ == "__main__":
    main()
