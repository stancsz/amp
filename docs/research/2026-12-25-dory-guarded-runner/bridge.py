"""Research-only bridge to the shared syntax checker inside the task container."""
from pathlib import Path
import json
import sys

GUARD = Path(__file__).resolve().parents[1] / "2026-12-25-dory-syntax-guard"
sys.path.insert(0, str(GUARD))
from guard import FinishGuard


def check_container(docker, python, name):
    # The script is trusted research code. The repository files are compiled
    # without importing or executing them.
    source = (GUARD / "guard.py").read_text(encoding="utf8")
    source += """
import json, subprocess
changed = subprocess.check_output(
    ["git", "-c", "core.fileMode=false", "diff", "--name-only", "-z", "HEAD"],
    cwd="/testbed").decode("utf8").split("\\0")
print(json.dumps(check_files("/testbed", [p for p in changed if p])))
"""
    result = json.loads(docker("exec", "-w", "/testbed", name, python, "-c", source))
    if not isinstance(result, list):
        raise ValueError("invalid syntax check result")
    return result


def finish_result(state, docker, python, name):
    return state.finish(check_container(docker, python, name))
