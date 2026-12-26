"""One-shot matched ablation. Requires an independently attested running local model.

No model or service is started here. Grader data is never mounted in containers.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import urllib.request
import uuid

from protocol import ARMS, Budget, CALLS, DORY_SHA, digest, normalize_packet, validate_identity, validate_selection
from freeze import sha
from transport import Transport
import amp_guidance
import process_guard
import prior_budget
from layers import GPU_LAYERS, full_offload, model_layers
from token_check import Counter, ContextOverflow
from http.server import HTTPServer

RESEARCH = Path(__file__).resolve().parents[1]
sys.path.extend(str(RESEARCH / name) for name in (
    "2026-12-25-dory-issue-repair", "2026-12-25-dory-guarded-runner",
    "2026-12-25-dory-guidance-fixtures", "2026-12-25-dory-guided-pilot"))
import repair
import bridge
spec = importlib.util.spec_from_file_location("ablation_guidance", RESEARCH / "2026-12-25-dory-guided-pilot/run_guarded.py")
guided = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guided)
# Historical helpers modify sys.path while importing their own dependencies.
sys.path.insert(0, str(Path(__file__).resolve().parent))


def base_packet(issue, history):
    return normalize_packet(guided.guided_prompt(issue, history))


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def preflight(config, frozen):
    amp_guidance.verify_sources()
    selection = json.loads((frozen / "selection.json").read_text(encoding="utf8"))
    validate_selection(selection["ids"], selection["excluded_ids"])
    if sha(frozen / "prompts.json") != selection["prompts_sha256"]:
        raise ValueError("prompt digest mismatch")
    issues = json.loads((frozen / "prompts.json").read_text(encoding="utf8"))
    if [i["instance_id"] for i in issues] != selection["ids"]:
        raise ValueError("case mismatch")
    images = json.loads((frozen / "images.json").read_text(encoding="utf8"))["images"]
    if set(images) != set(selection["ids"]):
        raise ValueError("image mismatch")
    model, amp, log = (Path(config[k]).resolve() for k in ("model", "amp", "startup_log"))
    if file_hash(model) != DORY_SHA or file_hash(amp) != config["amp_sha256"]:
        raise ValueError("artifact identity mismatch")
    model_layers(model)
    if sha(log) != config["startup_sha"]:
        raise ValueError("startup log mismatch")
    text = log.read_text(encoding="utf-8-sig", errors="replace")
    if not (re.search(r"general\.architecture\s+str\s*=\s*dory2\b", text)
            and re.search(r"dory2\.num_loops\s+\w+\s*=\s*4\b", text)
            and full_offload(text)
            and re.search(r"n_ctx_seq\s*=\s*16384\b", text)
            and re.search(r"n_seq_max\s*=\s*1\b", text)
            and "CUDA0" in text and "model loaded" in text):
        raise ValueError("full GPU placement and model startup not attested")
    if file_hash(Path(config["token_helper"])) != config["token_helper_sha256"]:
        raise ValueError("token helper identity mismatch")
    process_guard.check(config, file_hash)
    return issues, images, model, amp


def invoke(arm, packet, directory, step, amp, root):
    if arm == "direct":
        request = urllib.request.Request("http://127.0.0.1:11435/direct",
            json.dumps(packet, ensure_ascii=False).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)["content"]
    path = directory / f"request-{step}.json"
    save(path, packet)
    args = [str(amp), "--request", str(path), "--model", "dory2:bf16",
            "--effort", "high", "--prompt-tokens", "2304", "--timeout-ms", "120000"]
    check = subprocess.run([args[0], "validate", *args[1:], "--review"], check=True,
                           capture_output=True, text=True, encoding="utf8")
    review = json.loads(check.stdout)["review_sha256"]
    result = subprocess.run([args[0], "run", *args[1:], "--provider", "ollama",
             "--review-sha256", review, "--once", str(directory / f"{step}.once"), "--no-telemetry"],
             capture_output=True, text=True, encoding="utf8", timeout=130)
    response = json.loads(result.stdout)
    receipt = response.get("receipt") or {}
    if (result.returncode or response.get("status") != "completed"
            or receipt.get("provider") != "ollama" or receipt.get("served_model") != "dory2:bf16"
            or receipt.get("dispatch_count") != 1 or receipt.get("synthetic") is not False):
        raise ValueError("AMP dispatch failed; no retry")
    return response["contribution"]["text"]


def execute(config, frozen, root, prior_run=None):
    issues, images, model, amp = preflight(config, frozen)
    prior = prior_budget.verify(prior_run) if prior_run else {}
    budget = Budget([i["instance_id"] for i in issues], prior)
    counter = Counter(config["token_helper"], model)
    try:
        for issue in issues:
            base = base_packet(issue, [])
            counter.count(amp_guidance.enabled(base), "amp")
            counter.count(base, "direct")
    except Exception:
        counter.close()
        raise
    # Exclusive directory creation prevents an accidental second launch on the same run path.
    root.mkdir(exist_ok=False, parents=True)
    run_id = uuid.uuid4().hex
    save(root / "run.json", {"run": run_id, "started": now(), "config": config,
                              "prior_run": str(prior_run.resolve()) if prior_run else None,
                              "prior_reserved_calls": sum(prior.values()),
                              "frozen_selection_sha": sha(frozen / "selection.json"),
                              "images_sha": sha(frozen / "images.json")})
    server = HTTPServer(("127.0.0.1", 11435), Transport)
    server.evidence_root, server.model_path = root, model
    server.startup_sha, server.gpu_layers, server.seen = config["startup_sha"], GPU_LAYERS, set()
    server.check_process = lambda: process_guard.check_live(config)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    predictions = {arm: [] for arm in ARMS}
    try:
        for issue in issues:
            case = issue["instance_id"]
            for arm in ARMS:
                directory = root / (case + "-" + arm)
                directory.mkdir()
                name = "amp-ablation-" + uuid.uuid4().hex
                owned, history = False, []
                outcome = "budget_exhausted"
                start = time.perf_counter()
                try:
                    repair.docker("run", "--pull", "never", "-d", "--name", name, "--network", "none",
                        "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--pids-limit", "128",
                        "--memory", "4g", "--cpus", "2", "--entrypoint", "/bin/bash",
                        images[case]["image"], "-c", "sleep infinity")
                    owned = True
                    repair.docker("exec", "-w", "/testbed", name, "git", "reset", "--hard", issue["base_commit"])
                    if repair.docker("exec", "-w", "/testbed", name, "git", "rev-parse", "HEAD").strip() != issue["base_commit"]:
                        raise ValueError("base mismatch")
                    repair.docker("cp", str(repair.TOOL.resolve()), name + ":/tmp/amp_issue_tool.py")
                    syntax = bridge.FinishGuard()
                    with (directory / "trace.jsonl").open("x", encoding="utf8") as trace:
                        for step in range(budget.remaining(case, arm)):
                            base = base_packet(issue, history)
                            packet = amp_guidance.enabled(base) if arm == "amp" else base
                            try:
                                prompt_tokens = counter.count(packet, arm)
                            except ContextOverflow:
                                outcome = "context_overflow"
                                break
                            context = dict(run=run_id, case=case, arm=arm, step=step, packet_sha=digest(packet))
                            save(directory / f"context-{step}.json", context)
                            (root / "context.json").write_text(json.dumps(context), encoding="utf8")
                            budget.reserve(case, arm, step)
                            begin = time.perf_counter()
                            content = invoke(arm, packet, directory, step, amp, root)
                            elapsed = round((time.perf_counter() - begin) * 1000)
                            events = [json.loads(line) for line in (root / "events.jsonl").read_text(encoding="utf8").splitlines()]
                            matched = [e for e in events if all(e.get(k) == v for k, v in context.items())]
                            if len(matched) != 1:
                                raise ValueError("runtime event missing or duplicated")
                            validate_identity(matched[0], run_id, case, arm, step, digest(packet))
                            action, result = {}, {}
                            try:
                                action = json.loads(content)
                                if not isinstance(action, dict) or action.get("op") not in (
                                        "list", "read", "search", "replace", "create", "test", "finish"):
                                    raise ValueError("invalid action")
                                if action["op"] == "finish":
                                    result = bridge.finish_result(syntax, repair.docker, repair.PYTHON, name)
                                elif guided.guidance_path(action)[1] is not None:
                                    result = {"error": "invalid repository path"}
                                else:
                                    result = json.loads(repair.docker("exec", "-i", "-w", "/testbed", name,
                                        repair.PYTHON, "/tmp/amp_issue_tool.py", data=json.dumps(action), timeout=105))
                            except (ValueError, KeyError, subprocess.SubprocessError) as exc:
                                action, result = {}, {"error": type(exc).__name__}
                            row = {"action": action, "result": result, "elapsed_ms": elapsed,
                                   "prompt_tokens": prompt_tokens, "context": context}
                            trace.write(json.dumps(row, ensure_ascii=False) + "\n")
                            trace.flush()
                            history.append(row)
                            if action.get("op") == "finish" and result.get("status") == "accept":
                                outcome = "accepted"
                                break
                except Exception as exc:
                    outcome = "infrastructure_failure_" + type(exc).__name__
                    raise
                finally:
                    if owned:
                        try:
                            diff = repair.docker("exec", "-w", "/testbed", name, "git", "-c", "core.fileMode=false",
                                                 "diff", "--binary", "HEAD")
                            (directory / "patch.diff").write_text(diff, encoding="utf8", newline="\n")
                            predictions[arm].append({"instance_id": case, "model_name_or_path": arm, "model_patch": diff})
                        finally:
                            repair.docker("rm", "-f", name)
                    save(directory / "outcome.json", {"run": run_id, "case": case, "arm": arm,
                         "outcome": outcome, "calls": budget.used.get((case, arm), 0),
                         "wall_ms": round((time.perf_counter() - start) * 1000),
                         "patch_sha": sha(directory / "patch.diff") if (directory / "patch.diff").exists() else None,
                         "trace_sha": sha(directory / "trace.jsonl") if (directory / "trace.jsonl").exists() else None})
                print(case, arm, outcome, flush=True)
        for arm, rows in predictions.items():
            with (root / (arm + ".jsonl")).open("x", encoding="utf8") as f:
                for row in rows:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
        save(root / "complete.json", {"run": run_id, "ended": now(), "calls": sum(budget.used.values())})
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
        counter.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("config", type=Path)
    p.add_argument("frozen", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--prior-run", type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if not a.execute:
        p.error("explicit --execute required")
    execute(json.loads(a.config.read_text(encoding="utf8")), a.frozen.resolve(), a.output.resolve(), a.prior_run.resolve())
