"""Offline full-file replay of saved patches against pinned local images."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

from names import check_pair

PILOT = Path(__file__).resolve().parents[1] / "2026-12-25-dory-real-pilot"
CASES = {"pytest-dev__pytest-5631": "src/_pytest/compat.py",
         "sympy__sympy-13372": "sympy/core/evalf.py"}


def run(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True).stdout


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("baseline", type=Path)
    p.add_argument("guarded", type=Path)
    args = p.parse_args()
    images = json.loads((PILOT / "images.json").read_text(encoding="utf8"))
    assert not check_pair("control.py", b"x = 1\n", b"x = 2\n")
    assert not check_pair("dynamic.py", b"pass\n", b"from x import *\ny = unknown\n")
    assert check_pair("bad.py", b"pass\n", b"def f():\n    return np\n")
    results = {}
    for case, filename in CASES.items():
        image = images[case]
        run("docker", "image", "inspect", image)
        name = "amp-offline-names-" + uuid.uuid4().hex
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / filename
            source.parent.mkdir(parents=True)
            run("docker", "create", "--pull=never", "--network", "none",
                "--name", name, "--entrypoint", "/bin/true", image)
            try:
                run("docker", "cp", name + ":/testbed/" + filename, str(source))
            finally:
                run("docker", "rm", name)
            original = source.read_bytes()
            variants = [("baseline-dory", args.baseline, "dory"),
                        ("baseline-luna", args.baseline, "luna")]
            if case == "pytest-dev__pytest-5631":
                variants.append(("guarded-dory", args.guarded, "dory"))
            for label, root_dir, arm in variants:
                patch = (root_dir / (case + "-" + arm) / "patch.diff").resolve()
                text = patch.read_text(encoding="utf8")
                paths = re.findall(r"^diff --git a/(\S+) b/(\S+)$", text, re.M)
                index = re.search(r"^index ([0-9a-f]+)\.\.([0-9a-f]+)", text, re.M)
                if paths != [(filename, filename)] or not index or not blob(original).startswith(index[1]):
                    raise ValueError("patch base or path mismatch")
                source.write_bytes(original)
                git = ("git", "-c", "core.autocrlf=false", "-c", "core.eol=lf")
                run(*git, "apply", "--no-index", "--check", str(patch), cwd=root)
                run(*git, "apply", "--no-index", str(patch), cwd=root)
                changed = source.read_bytes()
                if not blob(changed).startswith(index[2]):
                    raise ValueError("patch postimage mismatch")
                results[case + "/" + label] = check_pair(filename, original, changed)
    assert results["pytest-dev__pytest-5631/guarded-dory"][0]["name"] == "np"
    for key, errors in results.items():
        if key != "pytest-dev__pytest-5631/guarded-dory":
            assert not errors, (key, errors)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
