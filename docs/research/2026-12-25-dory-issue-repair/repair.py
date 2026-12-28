"""Paired AMP issue repair in disposable, network-isolated SWE-bench containers.

The agent reads only issue text, the base checkout and its own tool results.
Official test patches and reference patches belong to the separate grader.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import uuid

ARMS = {"dory": ("ollama", "dory2:bf16"), "luna": ("codex", "gpt-6-luna")}
IMAGES = {
    "pallets__flask-5014": "swebench/sweb.eval.x86_64.pallets_1776_flask-5014@sha256:bde4fbdafa36141d4396944da88ec37aabdef612ed36920090675bccd0ca5d72",
    "sympy__sympy-23534": "swebench/sweb.eval.x86_64.sympy_1776_sympy-23534@sha256:8a18511507a128964f0a001f54354370b84f4598d59b43d8df24163ba560a516",
    "pytest-dev__pytest-5809": "swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-5809@sha256:0185f5d9efb9cf1364122a7eff7fc5f02227698d01f7e4f2d593917816df42d3",
}
MAX_CALLS = 24
PYTHON = "/opt/miniconda3/envs/testbed/bin/python"
TOOL = Path(__file__).with_name("container_tool.py")


def docker(*args, data=None, timeout=120):
    return subprocess.run(["docker", *args], input=data, capture_output=True, text=True,
                          encoding="utf-8", check=True, timeout=timeout).stdout


def prompt(issue, history):
    recent = []
    for i, row in enumerate(history):
        action = row["action"]
        brief = {k: v for k, v in action.items() if k in ("op", "path", "query", "start", "end")}
        result = row["result"]
        encoded = json.dumps(result, ensure_ascii=False)
        recent.append({"step": i, "action": brief, "result": encoded[:7000 if i == len(history)-1 else 800]})
    recent = recent[-8:]
    instruction = (
        "Repair the repository issue in the checked-out working tree. Use one JSON action per response. "
        "Available actions are list(path), read(path,start,end) with 1-based inclusive lines, "
        "search(query,path) for literal text, replace(path,old,new) for one exact unique text match, "
        "create(path,text) for a new file, test(path) for an existing test selector, and finish. "
        "Return objects such as {\"op\":\"read\",\"path\":\"file.py\",\"start\":1,\"end\":80} "
        "or {\"op\":\"replace\",\"path\":\"file.py\",\"old\":\"exact existing text\",\"new\":\"replacement\"}. "
        "Use exact text from read results including indentation. Test changes when possible. "
        "Finish when the fix is ready. The grader's tests are unavailable during the task. "
        "The action budget is 24. "
    )
    task = instruction + "\nIssue: " + issue["problem_statement"] + "\nRecent tool history: " + json.dumps(recent, ensure_ascii=False)
    return {"schema_version": 1, "operation": "prompt", "goal": "Repair the repository issue",
            "payload": {"task": task}}


def fingerprint(packet):
    return hashlib.sha256(json.dumps(packet, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def run(args):
    issues = json.loads(args.prompts.read_text(encoding="utf-8"))
    if [i["instance_id"] for i in issues] != list(IMAGES):
        raise ValueError("unexpected selection")
    args.work.mkdir(parents=True, exist_ok=True)
    with args.trace.open("x", encoding="utf-8") as trace:
        for issue in issues:
            ident = issue["instance_id"]
            for arm, (provider, model) in ARMS.items():
                name = "amp-issue-" + uuid.uuid4().hex
                directory = args.work / (ident + "-" + arm)
                directory.mkdir(exist_ok=False)
                history, status, owned = [], "budget_exhausted", False
                try:
                    docker("run", "-d", "--name", name, "--network", "none", "--cap-drop", "ALL",
                           "--security-opt", "no-new-privileges", "--pids-limit", "128",
                           "--memory", "4g", "--cpus", "2", "--entrypoint", "/bin/bash",
                           IMAGES[ident], "-c", "sleep infinity")
                    owned = True
                    docker("exec", "-w", "/testbed", name, "git", "reset", "--hard", issue["base_commit"])
                    head = docker("exec", "-w", "/testbed", name, "git", "rev-parse", "HEAD").strip()
                    if head != issue["base_commit"]:
                        raise ValueError("base checkout mismatch")
                    docker("cp", str(TOOL.resolve()), name + ":/tmp/amp_issue_tool.py")
                    for step in range(MAX_CALLS):
                        packet = prompt(issue, history)
                        request = directory / f"request-{step}.json"
                        request.write_text(json.dumps(packet, ensure_ascii=False), encoding="utf-8")
                        base = [str(args.amp.resolve()), "--request", str(request.resolve()), "--model", model,
                                "--effort", "high", "--prompt-tokens", "2304", "--timeout-ms", "120000"]
                        check = subprocess.run([base[0], "validate", *base[1:], "--review"], check=True,
                                               capture_output=True, text=True, encoding="utf-8")
                        sha = json.loads(check.stdout)["review_sha256"]
                        start = time.perf_counter()
                        proc = subprocess.run([base[0], "run", *base[1:], "--provider", provider,
                            "--review-sha256", sha, "--once", str((directory / f"{step}.once").resolve()),
                            "--no-telemetry"], capture_output=True, text=True, encoding="utf-8", errors="replace")
                        elapsed = round((time.perf_counter() - start) * 1000)
                        try:
                            response = json.loads(proc.stdout)
                        except ValueError:
                            response = {"status": "capture_failed"}
                        source = response.get("contribution", {}).get("text", "")
                        action, result = {}, {}
                        if response.get("status") == "completed":
                            try:
                                action = json.loads(source)
                                if not isinstance(action, dict) or action.get("op") not in (
                                        "list", "read", "search", "replace", "create", "test", "finish"):
                                    raise ValueError("invalid action")
                                if action["op"] != "finish":
                                    result = json.loads(docker("exec", "-i", "-w", "/testbed", name, PYTHON,
                                        "/tmp/amp_issue_tool.py", data=json.dumps(action), timeout=105))
                            except (ValueError, KeyError, subprocess.SubprocessError) as e:
                                action = {}
                                result = {"error": type(e).__name__}
                        row = {"id": ident, "arm": arm, "step": step, "packet_sha256": fingerprint(packet),
                               "source": source, "action": action, "result": result,
                               "status": response.get("status"), "receipt": response.get("receipt"),
                               "elapsed_ms": elapsed, "exit_code": proc.returncode}
                        trace.write(json.dumps(row, ensure_ascii=False) + "\n")
                        trace.flush()
                        if response.get("status") != "completed":
                            status = "inference_failure"
                            break
                        history.append(row)
                        if action.get("op") == "finish":
                            status = "finished"
                            break
                    patch = docker("exec", "-w", "/testbed", name, "git", "-c", "core.fileMode=false",
                                   "diff", "--binary", "HEAD")
                    (directory / "patch.diff").write_text(patch, encoding="utf-8", newline="\n")
                    (directory / "status.json").write_text(json.dumps({"status": status, "calls": step + 1,
                        "patch_sha256": hashlib.sha256(patch.encode()).hexdigest()}), encoding="utf-8")
                    print(ident, arm, status, len(history), flush=True)
                finally:
                    if owned:
                        docker("rm", "-f", name)


def main():
    p = argparse.ArgumentParser()
    for key in ("prompts", "trace", "work", "amp"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    if not args.execute:
        p.error("explicit --execute required")
    run(args)


if __name__ == "__main__":
    main()
