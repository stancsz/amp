"""Offline validation and explicitly authorized grading for the frozen guided pilot."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
GUIDED = HERE.parent / "2026-12-25-dory-guided-pilot"
sys.path.insert(0, str(HERE.parent / "2026-12-25-dory-real-pilot"))
import bound_grade as gate

PROTOCOL_SHA = "c4e5c3b95dfc8dbaeec69297d83afdd3380919165fee2967b1342fbedaa4ccce"


def prepare(manifest_path, partial=False):
    base = manifest_path.resolve().parent
    manifest = gate.read(manifest_path)
    protocol = gate.read(GUIDED / "protocol.json")
    if gate.sha(GUIDED / "protocol.json") != PROTOCOL_SHA or manifest["protocol_sha256"] != PROTOCOL_SHA:
        raise ValueError("guided protocol mismatch")
    for name, digest in protocol["files"].items():
        if gate.sha(GUIDED / name) != digest:
            raise ValueError("frozen source mismatch")
    if protocol["limits"] != {"calls": 24, "timeout_ms": 120000, "total_calls": 144}:
        raise ValueError("frozen limits mismatch")
    if manifest["cases"] != protocol["eligible"] or manifest["calls_per_arm"] != 24 or not manifest["run_id"]:
        raise ValueError("case or budget mismatch")
    for filename, key in (("prompts.json", "prompts_sha256"), ("grader-dataset.json", "dataset_sha256"),
                          ("selection.json", "selection_sha256")):
        if gate.sha(base / filename) != protocol[key]:
            raise ValueError("frozen input mismatch")
    if manifest["prompts_sha256"] != protocol["prompts_sha256"]:
        raise ValueError("manifest prompt mismatch")
    if [p["instance_id"] for p in gate.read(base / "prompts.json")] != protocol["eligible"]:
        raise ValueError("prompt order mismatch")
    if gate.read(base / "images.json") != protocol["images"]:
        raise ValueError("image map mismatch")
    if manifest["dataset"] != {"path": "grader-dataset.json", "sha256": protocol["dataset_sha256"]}:
        raise ValueError("dataset reference mismatch")
    expected = {(case, arm) for case in protocol["eligible"] for arm in ("dory", "luna")}
    groups = manifest["groups"]
    keys = [(g["case"], g["arm"]) for g in groups]
    if len(set(keys)) != len(keys) or not set(keys) <= expected or not keys:
        raise ValueError("invalid groups")
    missing = expected - set(keys)
    if missing and not partial:
        raise ValueError("incomplete bundle requires explicit partial mode")
    if missing and set(map(tuple, manifest.get("unavailable", []))) != missing:
        raise ValueError("missing groups must be explicitly accounted for")
    if not missing and manifest.get("unavailable"):
        raise ValueError("unexpected unavailable groups")
    patches = {key: gate.validate_group(manifest, group, base, datetime.now(timezone.utc))
               for key, group in zip(keys, groups)}
    return manifest, patches, missing


def grade(manifest_path, output, partial=False, invoke=subprocess.run):
    manifest, patches, missing = prepare(manifest_path, partial)
    base = manifest_path.resolve().parent
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, AMP_SWE_IMAGES=str(GUIDED / "protocol.json"), PYTHONUTF8="1",
               PYTHONIOENCODING="utf-8")
    for arm in ("dory", "luna"):
        rows = [{"instance_id": case, "model_name_or_path": arm,
                 "model_patch": patches[case, arm].read_bytes().decode("utf8")}
                for case in manifest["cases"] if (case, arm) in patches]
        if not rows:
            continue
        pred = output / (arm + ".jsonl")
        with pred.open("x", encoding="utf8", newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        run_id = manifest["run_id"] + ("-partial-" if missing else "-full-") + arm
        invoke([sys.executable, str(gate.GRADER), "--predictions_path", str(pred),
                "--run_id", run_id, "--dataset_name", str(base / "grader-dataset.json"),
                "--split", "test", "--max_workers", "1"], cwd=output, env=env, check=True)
    return {"mode": "partial" if missing else "full", "unavailable": sorted(missing),
            "paired_cases": [c for c in manifest["cases"] if (c, "dory") in patches and (c, "luna") in patches]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--partial", action="store_true")
    parser.add_argument("--execute-grading", action="store_true")
    args = parser.parse_args()
    if args.execute_grading:
        print(grade(args.manifest, args.output, args.partial))
    else:
        manifest, patches, missing = prepare(args.manifest, args.partial)
        print("Validated", len(patches), "groups; unavailable", sorted(missing))


if __name__ == "__main__":
    main()
