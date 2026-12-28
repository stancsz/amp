"""Run existing repository tests on isolated base and saved patch variants."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import uuid

PILOT = Path(__file__).resolve().parents[1] / "2026-12-25-dory-real-pilot"
CASE = "pytest-dev__pytest-5631"
BASE = "cb828ebe70b4fa35cd5f9a7ee024272237eab351"
PYTHON = "/opt/miniconda3/envs/testbed/bin/python"
TEST = "testing/python/integration.py::TestMockDecoration"


def docker(*args, check=True, timeout=180):
    return subprocess.run(["docker", *args], capture_output=True, text=True,
                          encoding="utf8", errors="replace", check=check, timeout=timeout)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("baseline", type=Path)
    p.add_argument("guarded", type=Path)
    p.add_argument("latest", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    image = json.loads((PILOT / "images.json").read_text(encoding="utf8"))[CASE]
    variants = {"base": None, "baseline-dory": a.baseline / (CASE + "-dory/patch.diff"),
                "baseline-luna": a.baseline / (CASE + "-luna/patch.diff"),
                "guarded-dory": a.guarded / (CASE + "-dory/patch.diff"),
                "latest-dory": a.latest / (CASE + "-dory/patch.diff")}
    a.output.mkdir(exist_ok=False)
    results = {}
    for label, patch in variants.items():
        name = "amp-visible-" + uuid.uuid4().hex
        docker("run", "-d", "--pull=never", "--name", name, "--network", "none",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
               "--pids-limit", "128", "--memory", "4g", "--cpus", "2",
               "--entrypoint", "/bin/bash", image, "-c", "sleep infinity")
        try:
            def inside(*args, **kw):
                return docker("exec", "-w", "/testbed", name, *args, **kw)
            inside("git", "reset", "--hard", BASE)
            if inside("git", "rev-parse", "HEAD").stdout.strip() != BASE:
                raise ValueError("unexpected base commit")
            if inside("git", "status", "--porcelain").stdout.strip():
                raise ValueError("base checkout dirty")
            if patch:
                docker("cp", str(patch.resolve()), name + ":/tmp/amp.patch")
                inside("git", "apply", "--check", "/tmp/amp.patch")
                inside("git", "apply", "/tmp/amp.patch")
            start = time.perf_counter()
            test = inside(PYTHON, "-m", "pytest", "-q", TEST, check=False, timeout=180)
            elapsed = time.perf_counter() - start
            output = test.stdout + "\n" + test.stderr
            (a.output / (label + ".log")).write_text(output, encoding="utf8")
            results[label] = {"exit": test.returncode, "seconds": round(elapsed, 3),
                              "patch_sha256": hashlib.sha256(patch.read_bytes()).hexdigest() if patch else None}
        finally:
            docker("rm", "-f", name)
    (a.output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
