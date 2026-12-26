"""Read-only Windows checks binding the endpoint to an attested GPU process."""
import json
import hashlib
import os
from pathlib import Path
import subprocess


def listener_pids(port):
    output = subprocess.check_output(["netstat", "-ano", "-p", "tcp"], text=True, errors="replace")
    result = set()
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 5 and fields[0] == "TCP" and fields[3] == "LISTENING":
            if fields[1] == f"127.0.0.1:{port}":
                result.add(int(fields[4]))
    return result


def process_record(pid):
    env = {**os.environ, "AMP_CHECK_PID": str(int(pid))}
    command = ("$p = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $env:AMP_CHECK_PID); "
               "if (!$p) { exit 1 }; "
               "@{exe=$p.ExecutablePath; command=$p.CommandLine; "
               "created=$p.CreationDate.ToUniversalTime().ToString('o')} | ConvertTo-Json -Compress")
    return json.loads(subprocess.check_output(["powershell", "-NoProfile", "-Command", command],
                                              env=env, text=True, encoding="utf8"))


def validate_record(record, config, listeners, gpu_pids):
    pid = config["server_pid"]
    if listeners != {pid} or pid not in gpu_pids:
        raise ValueError("endpoint or GPU process mismatch")
    if Path(record["exe"]).resolve() != Path(config["server_exe"]).resolve():
        raise ValueError("server executable mismatch")
    if str(Path(config["model"]).resolve()).casefold() not in record["command"].casefold():
        raise ValueError("server model argument mismatch")
    if record["created"] != config["server_created"]:
        raise ValueError("server process generation mismatch")


def check(config, sha):
    if sha(Path(config["server_exe"])) != config["server_sha256"]:
        raise ValueError("server executable digest mismatch")
    check_live(config)


def check_live(config):
    log = Path(config["startup_log"])
    if hashlib.sha256(log.read_bytes()).hexdigest() != config["startup_sha"]:
        raise ValueError("startup snapshot changed")
    binding = {k: config[k] for k in ("server_pid", "server_created", "server_sha256",
                                       "startup_sha", "owner_script_sha256")}
    actual = hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
    if actual != config["startup_binding"]:
        raise ValueError("startup process binding mismatch")
    output = subprocess.check_output(["nvidia-smi", "--query-compute-apps=pid",
                                      "--format=csv,noheader,nounits"], text=True)
    pids = {int(line.strip()) for line in output.splitlines() if line.strip().isdigit()}
    validate_record(process_record(config["server_pid"]), config, listener_pids(18080), pids)
