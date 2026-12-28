"""Replay recorded edits against the pinned base without executing them."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
import uuid

from atomic import propose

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
    rows = [json.loads(s) for s in (a.run / (CASE + "-dory/trace.jsonl")).read_text(encoding="utf8").splitlines()]
    image = json.loads((PILOT / "images.json").read_text(encoding="utf8"))[CASE]
    name = "amp-atomic-" + uuid.uuid4().hex
    docker("run", "-d", "--pull=never", "--name", name, "--network", "none", "--cap-drop", "ALL",
           "--security-opt", "no-new-privileges", "--entrypoint", "/bin/bash", image, "-c", "sleep infinity")
    try:
        docker("exec", "-w", "/testbed", name, "git", "reset", "--hard", BASE)
        expected = docker("exec", "-w", "/testbed", name, "git", "rev-parse", "HEAD:" + FILE).decode().strip()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "base.py"
            docker("cp", name + ":/testbed/" + FILE, str(path))
            raw = path.read_bytes()
            if hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != expected:
                raise ValueError("base blob mismatch")
    finally:
        docker("rm", "-f", name)
    original = guarded = raw.decode("utf8")
    observations = []
    start = time.perf_counter()
    for row in rows:
        action = row["action"]
        if action.get("op") != "replace":
            continue
        if action.get("path") not in (FILE, "/testbed/" + FILE):
            raise ValueError("unexpected path")
        old, new = action["old"], action["new"]
        if row["result"].get("updated") == FILE:
            if original.count(old) != 1:
                raise ValueError("recorded successful edit mismatch")
            original = original.replace(old, new, 1)
        next_source, result = propose(guarded, old, new, FILE)
        observations.append({"step": row["step"], **result})
        if "error" in result:
            assert next_source == guarded
        guarded = next_source
    elapsed = time.perf_counter() - start
    # Sequential valid changes survive a rejected intermediate edit.
    s = "x = 1\n"
    s, r = propose(s, "1", "2", "sample.py")
    assert s == "x = 2\n" and "updated" in r
    t, r = propose(s, "2", ")", "sample.py")
    assert t == s and "error" in r
    t, r = propose(t, "2", "3", "sample.py")
    assert t == "x = 3\n" and "updated" in r
    t, r = propose(t, "absent", "4", "sample.py")
    assert t == "x = 3\n" and "error" in r
    print(json.dumps({"edits": observations, "replay_seconds": round(elapsed, 6),
        "final_equal": original == guarded, "original_sha256": hashlib.sha256(original.encode()).hexdigest(),
        "guarded_sha256": hashlib.sha256(guarded.encode()).hexdigest(),
        "controls": "valid, invalid, valid, nonunique passed"}, indent=2))


if __name__ == "__main__":
    main()
