"""Reconstruct recorded replacements offline and compile without execution."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import uuid

PILOT = Path(__file__).resolve().parents[1] / "2026-12-25-dory-real-pilot"
CASE = "pytest-dev__pytest-5631"
BASE = "cb828ebe70b4fa35cd5f9a7ee024272237eab351"
FILE = "src/_pytest/compat.py"


def docker(*args):
    return subprocess.run(["docker", *args], check=True, capture_output=True).stdout


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    a = p.parse_args()
    folder = a.run / (CASE + "-dory")
    rows = [json.loads(s) for s in (folder / "trace.jsonl").read_text(encoding="utf8").splitlines()]
    image = json.loads((PILOT / "images.json").read_text(encoding="utf8"))[CASE]
    name = "amp-trace-diagnosis-" + uuid.uuid4().hex
    docker("run", "-d", "--pull=never", "--name", name, "--network", "none", "--cap-drop", "ALL",
           "--security-opt", "no-new-privileges", "--entrypoint", "/bin/bash", image, "-c", "sleep infinity")
    try:
        docker("exec", "-w", "/testbed", name, "git", "reset", "--hard", BASE)
        expected = docker("exec", "-w", "/testbed", name, "git", "rev-parse", "HEAD:" + FILE).decode().strip()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "base.py"
            docker("cp", name + ":/testbed/" + FILE, str(path))
            raw = path.read_bytes()
            blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            if blob != expected:
                raise ValueError("base blob mismatch")
    finally:
        docker("rm", "-f", name)
    source = raw.decode("utf8")
    observations = []
    for row in rows:
        action, result = row["action"], row["result"]
        if action.get("op") != "replace" or result.get("updated") != FILE:
            continue
        if source.count(action["old"]) != 1:
            raise ValueError("recorded replacement not unique")
        source = source.replace(action["old"], action["new"], 1)
        try:
            compile(source, FILE, "exec")
            error = None
        except SyntaxError as exc:
            error = {"line": exc.lineno, "message": exc.msg}
        observations.append({"step": row["step"], "syntax_error": error,
                             "literal_backslash_n": "\\n" in action["new"]})
    print(json.dumps(observations, indent=2))


if __name__ == "__main__":
    main()
