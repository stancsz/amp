"""Copy base files from stopped pinned containers and compile saved patches."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

GUARD = Path(__file__).resolve().parents[1] / "2026-12-25-dory-syntax-guard"
sys.path.insert(0, str(GUARD))
from guard import check_files, check_sources, FinishGuard

IMAGES = Path(__file__).resolve().parents[1] / "2026-12-25-dory-real-pilot" / "images.json"
CASES = {"pytest-dev__pytest-5631": "src/_pytest/compat.py",
         "sympy__sympy-13372": "sympy/core/evalf.py"}


def run(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True).stdout


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("base", type=Path)
    args = p.parse_args()
    images = json.loads(IMAGES.read_text(encoding="utf-8"))
    results = {}
    # Valid syntax cannot detect a deliberately wrong implementation.
    assert not check_sources([("wrong.py", b"def add(a, b):\n    return a - b\n")])
    assert check_sources([("broken.py", b"def add(a, b):\n    return a + )\n")])
    for case, filename in CASES.items():
        image = images[case]
        run("docker", "image", "inspect", image)
        name = "amp-offline-guard-" + uuid.uuid4().hex
        created = False
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / filename
            source.parent.mkdir(parents=True)
            try:
                run("docker", "create", "--pull=never", "--network", "none",
                    "--name", name, "--entrypoint", "/bin/true", image)
                created = True
                run("docker", "cp", name + ":/testbed/" + filename, str(source))
            finally:
                if created:
                    run("docker", "rm", name)
            original = source.read_bytes()
            clean = check_files(root, [filename])
            if clean:
                raise ValueError("base file fails syntax check: " + case)
            for arm in ("dory", "luna"):
                patch = (args.base / (case + "-" + arm) / "patch.diff").resolve()
                text = patch.read_text(encoding="utf8")
                paths = re.findall(r"^diff --git a/(\S+) b/(\S+)$", text, re.M)
                index = re.search(r"^index ([0-9a-f]+)\.\.([0-9a-f]+)", text, re.M)
                if paths != [(filename, filename)] or not index or not blob(original).startswith(index[1]):
                    raise ValueError("patch base or path mismatch: " + case + "/" + arm)
                source.write_bytes(original)
                git = ("git", "-c", "core.autocrlf=false", "-c", "core.eol=lf")
                run(*git, "apply", "--no-index", "--check", str(patch), cwd=root)
                run(*git, "apply", "--no-index", str(patch), cwd=root)
                if not blob(source.read_bytes()).startswith(index[2]):
                    raise ValueError("patch postimage mismatch: " + case + "/" + arm)
                errors = check_files(root, [filename])
                state = FinishGuard()
                assert state.action()
                status = state.finish(errors)["status"]
                results[case + "/" + arm] = {"base_blob": blob(original),
                    "patched_blob": blob(source.read_bytes()), "errors": errors, "finish": status}
    assert results["pytest-dev__pytest-5631/dory"]["finish"] == "feedback"
    for key in ("pytest-dev__pytest-5631/luna", "sympy__sympy-13372/dory", "sympy__sympy-13372/luna"):
        assert results[key]["finish"] == "accept"
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
