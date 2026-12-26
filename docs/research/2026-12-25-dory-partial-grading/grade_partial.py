"""Grade only independently validated completed pilot groups. No model dispatch."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

PILOT = Path(__file__).resolve().parents[1] / "2026-12-25-dory-real-pilot"
sys.path.insert(0, str(PILOT))
import bound_grade as gate


def prepare(base):
    protocol = gate.read(PILOT / "protocol.json")
    for name, digest in protocol["files"].items():
        if gate.sha(PILOT / name) != digest:
            raise ValueError("frozen source changed: " + name)
    if gate.sha(base / "prompts.json") != protocol["prompts_sha256"]:
        raise ValueError("prompt mismatch")
    if [p["instance_id"] for p in gate.read(base / "prompts.json")] != protocol["eligible"]:
        raise ValueError("case mismatch")
    if protocol["limits"]["calls"] != 24:
        raise ValueError("budget mismatch")
    dataset = gate.read(base / "grader-dataset.json")
    prompts = gate.read(base / "prompts.json")
    if len(dataset) != len(prompts):
        raise ValueError("dataset count mismatch")
    for row, prompt in zip(dataset, prompts):
        if any(row[k] != prompt[k] for k in ("instance_id", "repo", "base_commit", "problem_statement")):
            raise ValueError("dataset prompt mismatch")
        case = row["instance_id"]
        report = base / "logs" / "run_evaluation" / "amp-dory-real-gold-v1" / "gold" / case / "report.json"
        if gate.sha(report) != protocol["gold_controls"][case]:
            raise ValueError("gold control report mismatch")
    groups = []
    for case in protocol["eligible"]:
        for arm in ("dory", "luna"):
            directory = base / (case + "-" + arm)
            if not (directory / "attestation.json").exists():
                continue
            att = gate.read(directory / "attestation.json")
            cap = gate.read(directory / "capture.json")
            receipts = cap["receipts"]
            if not receipts:
                raise ValueError("empty receipts")
            def ref(name):
                path = directory / name
                return {"path": str(path.relative_to(base)), "sha256": gate.sha(path)}
            # The original runner stopped before writing its manifest. These
            # bounds enclose existing capture records; they are not run timings.
            group = {"run_id": att["run_id"], "case": case, "arm": arm,
                     "started": min(r["captured_at"] for r in receipts),
                     "ended": att["captured_at"], "trace": ref("trace.jsonl"),
                     "patch": ref("patch.diff"), "attestation": ref("attestation.json")}
            if groups and group["run_id"] != groups[0]["run_id"]:
                raise ValueError("mixed runs")
            groups.append(group)
    if len(groups) != 5 or {(g["case"], g["arm"]) for g in groups} != {
        (case, arm) for case in protocol["eligible"] for arm in ("dory", "luna")
        if (case, arm) != ("sphinx-doc__sphinx-7590", "luna")
    }:
        raise ValueError("unexpected completed groups")
    manifest = {"run_id": groups[0]["run_id"], "cases": protocol["eligible"],
                "started": min(g["started"] for g in groups),
                "ended": max(g["ended"] for g in groups)}
    patches = {(g["case"], g["arm"]): gate.validate_group(
        manifest, g, base, datetime.now(timezone.utc)) for g in groups}
    return manifest, patches


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--execute-grading", action="store_true")
    parser.add_argument("--case", choices=["pytest-dev__pytest-5631", "sympy__sympy-13372",
                                           "sphinx-doc__sphinx-7590"])
    args = parser.parse_args()
    base = args.base.resolve()
    manifest, patches = prepare(base)
    if not args.execute_grading:
        print("Validated", len(patches), "completed groups")
        return
    output = args.output.resolve()
    output.mkdir(exist_ok=False, parents=True)
    dataset = base / "grader-dataset.json"
    # Dataset and image map were frozen by the pilot; validate image map against
    # the pinned protocol before grading. The dataset is used only by grader.
    if gate.read(base / "images.json") != gate.read(PILOT / "images.json"):
        raise ValueError("image map mismatch")
    env = dict(os.environ, AMP_SWE_IMAGES=str(PILOT / "images.json"), PYTHONUTF8="1",
               PYTHONIOENCODING="utf-8")
    for arm in ("dory", "luna"):
        pred = output / (arm + ".jsonl")
        with pred.open("x", encoding="utf8", newline="\n") as f:
            for case in manifest["cases"]:
                if (case, arm) in patches and (args.case is None or args.case == case):
                    f.write(json.dumps({"instance_id": case, "model_name_or_path": arm,
                                        "model_patch": patches[case, arm].read_bytes().decode("utf8")},
                                       ensure_ascii=False) + "\n")
        run_id = manifest["run_id"] + "-partial-utf8-" + arm
        subprocess.run([sys.executable, str(gate.GRADER), "--predictions_path", str(pred),
                        "--run_id", run_id, "--dataset_name", str(dataset), "--split", "test",
                        "--max_workers", "1"], cwd=output, env=env, check=True)


if __name__ == "__main__":
    main()
