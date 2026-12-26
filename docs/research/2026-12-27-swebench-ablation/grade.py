"""Run the official isolated SWE-bench grader on reconciled private outputs."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import uuid

from protocol import ARMS

WRAPPER = Path(__file__).resolve().parents[1] / "2026-12-25-dory-issue-confirmation/grade_confirmation.py"


def grade(python, data, predictions, output):
    data, predictions, output = data.resolve(), predictions.resolve(), output.resolve()
    output.mkdir(exist_ok=False, parents=True)
    env = {**os.environ, "AMP_SWE_IMAGES": str(data / "images.json"), "PYTHONUTF8": "1"}
    result = {}
    for arm in ARMS:
        work = output / arm
        work.mkdir()
        run_id = "amp-ablation-" + arm + "-" + uuid.uuid4().hex
        command = [str(python.resolve()), "-B", str(WRAPPER), "-d", str(data / "dataset.json"),
                   "-p", str(predictions / (arm + ".jsonl")), "--max_workers", "2",
                   "--cache_level", "instance", "-id", run_id]
        with (work / "grader.log").open("x", encoding="utf8") as log:
            proc = subprocess.run(command, cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT)
        reports = {}
        for path in work.glob(f"logs/run_evaluation/{run_id}/**/report.json"):
            for ident, record in json.loads(path.read_text(encoding="utf8")).items():
                if ident in reports:
                    raise ValueError("duplicate official report")
                reports[ident] = {"resolved": record.get("resolved"),
                                  "patch_successfully_applied": record.get("patch_successfully_applied")}
        result[arm] = {"run_id": run_id, "exit_code": proc.returncode, "reports": reports}
    with (output / "grades.json").open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("python", type=Path)
    p.add_argument("data", type=Path)
    p.add_argument("predictions", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    if not args.execute:
        p.error("explicit --execute required")
    grade(args.python, args.data, args.predictions, args.output)
