"""Run trusted syntax and new-global checks inside the isolated task container."""
import json
from pathlib import Path
import sys

from names import check_pair

SYNTAX = Path(__file__).resolve().parents[1] / "2026-12-25-dory-syntax-guard" / "guard.py"
sys.path.insert(0, str(SYNTAX.parent))
from guard import FinishGuard


def check_container(docker, python, name):
    source = SYNTAX.read_text(encoding="utf8") + "\n" + Path(__file__).with_name("names.py").read_text(encoding="utf8")
    source += """
import json, subprocess
from pathlib import Path
root = Path("/testbed").resolve()
changed = subprocess.check_output(
    ["git", "-c", "core.fileMode=false", "diff", "--name-only", "-z", "HEAD"],
    cwd=root).decode("utf8").split("\\0")
paths = [p for p in changed if p]
errors = check_files(root, paths)
if not errors:
    for p in paths:
        if not p.endswith(".py"):
            continue
        path = (root / p).resolve()
        if not path.is_relative_to(root):
            raise ValueError("unsafe path")
        base = subprocess.run(["git", "show", "HEAD:" + p], cwd=root, capture_output=True)
        original = base.stdout if base.returncode == 0 else b""
        errors.extend(check_pair(p, original, path.read_bytes()))
        if len(errors) >= 8:
            break
print(json.dumps(errors[:8]))
"""
    result = json.loads(docker("exec", "-w", "/testbed", name, python, "-c", source))
    if not isinstance(result, list):
        raise ValueError("invalid guard result")
    return result


def finish_result(state, docker, python, name):
    return state.finish(check_container(docker, python, name))
