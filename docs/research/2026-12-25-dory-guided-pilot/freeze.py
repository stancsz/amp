"""Freeze the screened development pilot before dispatch."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("private", type=Path)
    root = p.parse_args().private.resolve()
    read = lambda path: json.loads(path.read_text(encoding="utf8"))
    ids = [r["instance_id"] for r in read(root / "prompts.json")]
    selection = read(root / "selection.json")
    if ids != selection["ids"] or len(ids) != 3:
        raise ValueError("selection mismatch")
    controls = {}
    for ident in ids:
        report = root / "grade-work/logs/run_evaluation/amp-dory-guided-gold-v1/gold" / ident / "report.json"
        record = read(report)[ident]
        if not record.get("resolved") or not record.get("patch_successfully_applied"):
            raise ValueError("gold control failed: " + ident)
        controls[ident] = sha(report)
    files = ["freeze.py", "select_cases.py", "run_guarded.py",
             "../2026-12-25-dory-guidance-fixtures/guidance.py",
             "../2026-12-25-dory-atomic-edit/atomic_tool.py",
             "../2026-12-25-dory-atomic-edit/atomic.py",
             "../2026-12-25-dory-guarded-runner/bridge.py",
             "../2026-12-25-dory-syntax-guard/guard.py",
             "../2026-12-25-dory-issue-repair/repair.py",
             "../2026-12-25-dory-real-pilot/bound_grade.py",
             "../2026-12-25-dory-real-pilot/adapter.py",
             "../2026-12-25-dory-issue-confirmation/grade_confirmation.py"]
    protocol = {"eligible": ids, "limits": {"calls": 24, "timeout_ms": 120000, "total_calls": 144},
                "prompts_sha256": sha(root / "prompts.json"),
                "dataset_sha256": sha(root / "grader-dataset.json"),
                "selection_sha256": sha(root / "selection.json"),
                "images": read(root / "images.json"), "gold_controls": controls,
                "files": {name: sha(HERE / name) for name in files},
                "scope": "One fresh three-case matched pilot. No retries or confirmation."}
    with (HERE / "protocol.json").open("x", encoding="utf8") as f:
        json.dump(protocol, f, indent=2)
    print("Frozen", ids)


if __name__ == "__main__":
    main()

