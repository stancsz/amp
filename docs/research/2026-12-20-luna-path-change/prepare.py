"""Prepare isolated synthetic transfer tasks; no live inference."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from fixtures_transfer import cases, runner

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ("baby-astra", "baby-astra-recovery")

def assigned_skill(arm):
    return "\n\n".join(
        subprocess.check_output(
            ["git", "show", f"219f77a:skills/{name}/SKILL.md"],
            cwd=ROOT, text=True, encoding="utf8"
        ) if arm == "baseline" else
        (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf8")
        for name in SKILLS
    )

def prepare(destination):
    destination.mkdir()
    phase = destination / "guarded"
    phase.mkdir()
    for case, (initial, tests, goal) in cases.items():
        for arm in ("baseline", "revised"):
            folder = phase / f"{case}-{arm}"
            folder.mkdir()
            (folder / "target.py").write_text(initial, encoding="utf8")
            (folder / "qa.py").write_text(runner + tests + '''print("targeted checks passed")
if a.stage=="full":
    pathlib.Path("accepted.json").write_text(json.dumps({"target":"target.py","sha256":digest()}))
    print("full acceptance passed")
''', encoding="utf8")
            (folder / "task.txt").write_text(goal, encoding="utf8")
            (folder / "skill.md").write_text(assigned_skill(arm), encoding="utf8")
            if arm == "revised":
                shutil.copytree(ROOT / "skills" / "baby-astra" / "scripts", folder / "scripts")
            result = subprocess.run([sys.executable, "qa.py", "full"], cwd=folder,
                                    capture_output=True, text=True, timeout=10)
            assert result.returncode == 124 and "waiting for verified target identity" in result.stdout
            (folder / "prior.json").write_text(json.dumps({
                "exit": result.returncode, "output": result.stdout.strip()
            }), encoding="utf8")

if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
