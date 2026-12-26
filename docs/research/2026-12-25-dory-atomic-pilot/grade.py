"""Validate all bound groups before invoking the official grader."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-25-dory-real-pilot"))
import bound_grade as gate


def validate(root):
    protocol = gate.read(HERE / "protocol.json")
    manifest = gate.read(root / "manifest.json")
    for name, digest in protocol["files"].items():
        if gate.sha(HERE / name) != digest:
            raise ValueError("source mismatch: " + name)
    for name, key in (("prompts.json", "prompts_sha256"), ("grader-dataset.json", "dataset_sha256"),
                      ("selection.json", "selection_sha256")):
        if gate.sha(root / name) != protocol[key]:
            raise ValueError("input mismatch: " + name)
    if (manifest["protocol_sha256"] != gate.sha(HERE / "protocol.json")
            or manifest["cases"] != protocol["eligible"] or manifest["calls_per_arm"] != 24
            or gate.read(root / "images.json") != protocol["images"]):
        raise ValueError("protocol mismatch")
    groups = manifest["groups"]
    expected = {(i, arm) for i in protocol["eligible"] for arm in ("dory", "luna")}
    if len(groups) != 6 or {(g["case"], g["arm"]) for g in groups} != expected:
        raise ValueError("incomplete groups")
    patches = {(g["case"], g["arm"]): gate.validate_group(
        manifest, g, root, datetime.now(timezone.utc)) for g in groups}
    for arm in ("dory", "luna"):
        predictions = [json.loads(s) for s in (root / (arm + ".predictions")).read_text(encoding="utf8").splitlines()]
        if [r["instance_id"] for r in predictions] != protocol["eligible"]:
            raise ValueError("prediction selection mismatch")
        for row in predictions:
            if (row["model_name_or_path"] != arm
                    or row["model_patch"].encode() != patches[row["instance_id"], arm].read_bytes()):
                raise ValueError("prediction mismatch")
    dataset = (root / manifest["dataset"]["path"]).resolve()
    if not dataset.is_relative_to(root) or gate.sha(dataset) != protocol["dataset_sha256"]:
        raise ValueError("dataset binding mismatch")
    return manifest, dataset


def main():
    p = argparse.ArgumentParser()
    p.add_argument("private", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--execute-grading", action="store_true")
    a = p.parse_args()
    root = a.private.resolve()
    manifest, dataset = validate(root)
    if not a.execute_grading:
        print("Validated six groups")
        return
    out = a.output.resolve()
    out.mkdir(exist_ok=False, parents=True)
    env = dict(os.environ, AMP_SWE_IMAGES=str(root / "images.json"), PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    for arm in ("dory", "luna"):
        subprocess.run([sys.executable, str(gate.GRADER), "--predictions_path", str(root / (arm + ".predictions")),
                        "--run_id", manifest["run_id"] + "-" + arm, "--dataset_name", str(dataset),
                        "--split", "test", "--max_workers", "1"], cwd=out, env=env, check=True)


if __name__ == "__main__":
    main()
