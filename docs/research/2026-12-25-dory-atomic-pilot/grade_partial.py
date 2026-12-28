"""Grade a verified saved group from an interrupted pilot without fabricating pairs."""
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
    for name, digest in protocol["files"].items():
        if gate.sha(HERE / name) != digest:
            raise ValueError("source mismatch")
    for name, key in (("prompts.json", "prompts_sha256"), ("grader-dataset.json", "dataset_sha256"),
                      ("selection.json", "selection_sha256")):
        if gate.sha(root / name) != protocol[key]:
            raise ValueError("input mismatch")
    if gate.read(root / "images.json") != protocol["images"]:
        raise ValueError("image mismatch")
    case = protocol["eligible"][0]
    folder = root / (case + "-dory")
    att = gate.read(folder / "attestation.json")
    capture = gate.read(folder / "capture.json")
    def ref(name):
        path = folder / name
        return {"path": str(path.relative_to(root)), "sha256": gate.sha(path)}
    # These bounds are derived from the saved receipts and attestation.
    start = min(r["captured_at"] for r in capture["receipts"])
    group = {"run_id": att["run_id"], "case": case, "arm": "dory", "started": start,
             "ended": att["captured_at"], "trace": ref("trace.jsonl"),
             "patch": ref("patch.diff"), "attestation": ref("attestation.json")}
    manifest = {"run_id": att["run_id"], "cases": protocol["eligible"], "started": start,
                "ended": att["captured_at"], "groups": [group]}
    patch = gate.validate_group(manifest, group, root, datetime.now(timezone.utc))
    return manifest, patch


def main():
    p = argparse.ArgumentParser()
    p.add_argument("private", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--execute-grading", action="store_true")
    a = p.parse_args()
    root = a.private.resolve()
    manifest, patch = validate(root)
    if not a.execute_grading:
        print("Validated one saved Dory group")
        return
    out = a.output.resolve()
    out.mkdir(exist_ok=False, parents=True)
    prediction = out / "dory.jsonl"
    with prediction.open("x", encoding="utf8") as f:
        f.write(json.dumps({"instance_id": manifest["cases"][0], "model_name_or_path": "dory",
                            "model_patch": patch.read_bytes().decode("utf8")}) + "\n")
    env = dict(os.environ, AMP_SWE_IMAGES=str(root / "images.json"), PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    subprocess.run([sys.executable, str(gate.GRADER), "--predictions_path", str(prediction),
                    "--run_id", manifest["run_id"] + "-dory-partial", "--dataset_name",
                    str(root / "grader-dataset.json"), "--split", "test", "--max_workers", "1"],
                   cwd=out, env=env, check=True)


if __name__ == "__main__":
    main()
