"""Bounded public-API contract feedback for the isolated research runner."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "2026-12-25-dory-guarded-runner"))
import bridge as syntax

sys.path.insert(0, str(ROOT / "2026-12-25-dory-public-contract"))
from replay import CONTRACT


def check_container(docker, python, name):
    errors = syntax.check_container(docker, python, name)
    if errors:
        return errors
    source = (
        "import pathlib, subprocess, sys, json\n"
        "p = pathlib.Path('/tmp/test_amp_public_contract.py')\n"
        "p.write_text(" + repr(CONTRACT) + ", encoding='utf8')\n"
        "try:\n"
        " r = subprocess.run([sys.executable, '-B', '-m', 'pytest', '-q', str(p)], "
        "capture_output=True, text=True, timeout=30)\n"
        " result = [] if r.returncode == 0 else "
        "[{'error':'public patch contract failed', 'diagnostics':(r.stdout+'\\n'+r.stderr)[-2000:]}]\n"
        "except subprocess.TimeoutExpired:\n"
        " result = [{'error':'public patch contract timed out'}]\n"
        "print(json.dumps(result))\n"
    )
    result = json.loads(docker("exec", "-w", "/testbed", name, python, "-c", source))
    if not isinstance(result, list):
        raise ValueError("invalid public contract result")
    return result


FinishGuard = syntax.FinishGuard


def finish_result(state, docker, python, name):
    return state.finish(check_container(docker, python, name))
