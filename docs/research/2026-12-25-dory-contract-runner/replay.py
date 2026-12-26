"""Public pytest/patch contract diagnostic, independent of benchmark tests."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
import uuid
import contract_bridge as bridge

PILOT = Path(__file__).resolve().parents[1] / "2026-12-25-dory-real-pilot"
CASE = "pytest-dev__pytest-5631"
BASE = "cb828ebe70b4fa35cd5f9a7ee024272237eab351"
PYTHON = "/opt/miniconda3/envs/testbed/bin/python"
CONTRACT = '''
from unittest.mock import DEFAULT, patch

TARGET = object()

class Ambiguous:
    def __bool__(self):
        raise ValueError("ambiguous truth value")

class ArrayLike:
    def __eq__(self, other):
        return Ambiguous()

def test_counterexample():
    try:
        ArrayLike() in [DEFAULT]
    except ValueError:
        pass
    else:
        assert False, "comparison must be ambiguous"

@patch(__name__ + ".TARGET", new=ArrayLike())
def test_explicit_replacement():
    assert isinstance(TARGET, ArrayLike)

@patch(__name__ + ".TARGET")
def test_default_replacement(mock_target):
    assert TARGET is mock_target
'''


def docker(*args, check=True):
    return subprocess.run(["docker", *args], capture_output=True, text=True,
                          encoding="utf8", errors="replace", check=check, timeout=180)


def main():
    p = argparse.ArgumentParser()
    for arg in ("baseline", "guarded", "latest", "output"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    image = json.loads((PILOT / "images.json").read_text(encoding="utf8"))[CASE]
    variants = {"base": None, "baseline-dory": a.baseline / (CASE + "-dory/patch.diff"),
                "baseline-luna": a.baseline / (CASE + "-luna/patch.diff"),
                "guarded-dory": a.guarded / (CASE + "-dory/patch.diff"),
                "latest-dory": a.latest / (CASE + "-dory/patch.diff")}
    a.output.mkdir(exist_ok=False)
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        testfile = Path(tmp) / "test_public_contract.py"
        testfile.write_text(CONTRACT, encoding="utf8")
        for label, patch in variants.items():
            name = "amp-contract-" + uuid.uuid4().hex
            docker("run", "-d", "--pull=never", "--name", name, "--network", "none",
                   "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                   "--pids-limit", "128", "--memory", "4g", "--cpus", "2",
                   "--entrypoint", "/bin/bash", image, "-c", "sleep infinity")
            try:
                def inside(*args, **kw):
                    return docker("exec", "-w", "/testbed", name, *args, **kw)
                inside("git", "reset", "--hard", BASE)
                if inside("git", "rev-parse", "HEAD").stdout.strip() != BASE:
                    raise ValueError("wrong base")
                if inside("git", "status", "--porcelain").stdout.strip():
                    raise ValueError("dirty base")
                if patch:
                    docker("cp", str(patch.resolve()), name + ":/tmp/amp.patch")
                    inside("git", "apply", "--check", "/tmp/amp.patch")
                    inside("git", "apply", "/tmp/amp.patch")
                docker("cp", str(testfile), name + ":/tmp/test_public_contract.py")
                start = time.perf_counter()
                def dispatch(*args):
                    return docker(*args).stdout
                errors = bridge.check_container(dispatch, PYTHON, name)
                elapsed = time.perf_counter() - start
                (a.output / (label + ".json")).write_text(json.dumps(errors, indent=2), encoding="utf8")
                results[label] = {"errors": len(errors), "seconds": round(elapsed, 3),
                                  "patch_sha256": hashlib.sha256(patch.read_bytes()).hexdigest() if patch else None}
            finally:
                docker("rm", "-f", name)
    (a.output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
