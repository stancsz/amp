"""Run the authorized local-only pilot while sampling the owned GPU process."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time


def sample(pid):
    processes = subprocess.run(
        ["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader"],
        capture_output=True, text=True, encoding="utf8", timeout=10, check=True).stdout
    matches = [line for line in processes.splitlines() if line.split(",")[0].strip() == str(pid)]
    memory = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,memory.used,memory.free", "--format=csv,noheader"],
        capture_output=True, text=True, encoding="utf8", timeout=10, check=True).stdout.splitlines()
    return {"at": datetime.now(timezone.utc).isoformat(), "pid": pid,
            "process_matches": matches, "gpu": memory}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--private", type=Path, required=True)
    p.add_argument("--amp", type=Path, required=True)
    p.add_argument("--server-pid", type=int, required=True)
    p.add_argument("--execute-local", action="store_true")
    a = p.parse_args()
    if not a.execute_local:
        p.error("explicit local authorization required")
    root = a.private.resolve()
    first = sample(a.server_pid)
    if not first["process_matches"]:
        raise ValueError("owned GPU process absent")
    with (root / "gpu-samples.jsonl").open("x", encoding="utf8") as samples, \
            (root / "runner.log").open("x", encoding="utf8") as log:
        proc = subprocess.Popen([sys.executable, "-X", "utf8", "-B",
            str(Path(__file__).with_name("run_local.py")), "--private", str(root),
            "--amp", str(a.amp.resolve()), "--execute"], stdout=log, stderr=subprocess.STDOUT)
        try:
            while True:
                record = sample(a.server_pid)
                samples.write(json.dumps(record) + "\n")
                samples.flush()
                if not record["process_matches"]:
                    raise ValueError("owned GPU process disappeared")
                if proc.poll() is not None:
                    break
                time.sleep(10)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=20)
        return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
