"""Start one scoped local GPU server and bind its startup log to the owned PID.

This command performs no generation. It keeps ownership until interrupted.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
import urllib.error
import urllib.request

from protocol import DORY_SHA
import process_guard
from layers import full_offload, model_layers


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def ready(text):
    return (re.search(r"general\.architecture\s+str\s*=\s*dory2\b", text)
            and re.search(r"dory2\.num_loops\s+\w+\s*=\s*4\b", text)
            and full_offload(text)
            and re.search(r"n_ctx_seq\s*=\s*16384\b", text)
            and re.search(r"n_seq_max\s*=\s*1\b", text)
            and "CUDA0" in text and "model loaded" in text)


def main():
    p = argparse.ArgumentParser()
    for name in ("server", "model", "amp", "helper", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--server-sha", required=True)
    p.add_argument("--amp-sha", required=True)
    p.add_argument("--helper-sha", required=True)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if not a.execute:
        p.error("explicit --execute required")
    if (sha(a.model) != DORY_SHA or sha(a.server) != a.server_sha or sha(a.amp) != a.amp_sha
            or sha(a.helper) != a.helper_sha):
        raise ValueError("artifact digest mismatch")
    model_layers(a.model)
    if process_guard.listener_pids(18080) or process_guard.listener_pids(11435):
        raise ValueError("research port already occupied")
    out = a.output.resolve()
    out.mkdir(exist_ok=False, parents=True)
    command = [str(a.server.resolve()), "-m", str(a.model.resolve()), "--host", "127.0.0.1",
               "--port", "18080", "-c", "16384", "-np", "1", "-ngl", "99", "--jinja", "-lv", "4",
               "--flash-attn", "on", "--override-kv", "dory2.num_loops=int:4,dory2.recurrent_kv_cache_mode=str:per_loop"]
    with (out / "server-live.log").open("xb", buffering=0) as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        try:
            record = process_guard.process_record(proc.pid)
            deadline = time.monotonic() + 300
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise ValueError("server exited before readiness")
                text = (out / "server-live.log").read_text(encoding="utf8", errors="replace")
                if ready(text) and process_guard.listener_pids(18080) == {proc.pid}:
                    try:
                        with urllib.request.urlopen("http://127.0.0.1:18080/health", timeout=3) as response:
                            if response.status == 200:
                                break
                    except (OSError, urllib.error.URLError):
                        pass
                time.sleep(2)
            else:
                raise ValueError("server startup or full GPU placement not attested")
            snapshot = out / "startup-evidence.log"
            snapshot.write_text(text, encoding="utf8", newline="\n")
            config = {"model": str(a.model.resolve()), "amp": str(a.amp.resolve()), "amp_sha256": a.amp_sha,
                      "server_exe": str(a.server.resolve()), "server_sha256": a.server_sha,
                      "server_pid": proc.pid, "server_created": record["created"],
                      "token_helper": str(a.helper.resolve()), "token_helper_sha256": a.helper_sha,
                      "startup_log": str(snapshot), "startup_sha": sha(snapshot),
                      "owner_script_sha256": sha(Path(__file__)),
                      "observed_utc": datetime.now(timezone.utc).isoformat()}
            binding = {k: config[k] for k in ("server_pid", "server_created", "server_sha256",
                                               "startup_sha", "owner_script_sha256")}
            config["startup_binding"] = hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
            process_guard.check(config, sha)
            with (out / "config.json").open("x", encoding="utf8") as f:
                json.dump(config, f, indent=2)
            print("Owned server ready", proc.pid, out / "config.json", flush=True)
            proc.wait()
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    main()
