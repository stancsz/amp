"""Bounded matched pilot. Run once with explicit authorization; never retry a group."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

HERE = Path(__file__).resolve().parents[1] / "2026-12-25-dory-real-pilot"
sys.path.insert(0, str(HERE))
OLD = HERE.parent / "2026-12-25-dory-issue-repair"
sys.path.insert(0, str(OLD))
import repair
import bound_grade as gate
sys.path.insert(0, str(HERE.parent / "2026-12-25-dory-guarded-runner"))
import bridge
sys.path.insert(0, str(HERE.parent / "2026-12-25-dory-guidance-fixtures"))
from guidance import dispatch_category, repo_path

GUIDANCE = " Use repository-relative paths such as src/module.py. Return one JSON action only."


def guidance_path(action):
    value = action.get("path", ".")
    if action.get("op") == "test" and isinstance(value, str):
        value = value.split("::", 1)[0]
    return repo_path(HERE, value)


def guided_prompt(issue, history):
    packet = repair.prompt(issue, history)
    packet["payload"]["task"] += GUIDANCE
    return packet


repair.TOOL = HERE.parent / "2026-12-25-dory-atomic-edit" / "atomic_tool.py"


def utc():
    return datetime.now(timezone.utc).isoformat()


def write(path, value):
    with path.open("x", encoding="utf8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)


def ref(path, root):
    return {"path": str(path.relative_to(root)), "sha256": gate.sha(path)}


def run(root, amp):
    protocol = gate.read(Path(__file__).with_name("protocol.json"))
    for name, digest in protocol["files"].items():
        if gate.sha(Path(__file__).parent / name) != digest:
            raise ValueError("source changed " + name)
    if gate.sha(root / "prompts.json") != protocol["prompts_sha256"]:
        raise ValueError("prompts changed")
    if (gate.sha(root / "grader-dataset.json") != protocol["dataset_sha256"]
            or gate.sha(root / "selection.json") != protocol["selection_sha256"]
            or gate.read(root / "images.json") != protocol["images"]
            or protocol["limits"]["calls"] != 24 or protocol["limits"]["total_calls"] != 144):
        raise ValueError("dataset, images or limits changed")
    issues = gate.read(root / "prompts.json")
    if [i["instance_id"] for i in issues] != protocol["eligible"]:
        raise ValueError("selection changed")
    if (root / "manifest.json").exists() or (root / "dory-events.jsonl").exists():
        raise ValueError("previous dispatch evidence exists; do not retry")
    run_id = "amp-dory-real-" + uuid.uuid4().hex
    started = utc()
    groups, predictions = [], {"dory": [], "luna": []}
    for issue in issues:
        ident = issue["instance_id"]
        for arm, (provider, model) in repair.ARMS.items():
            prefix = ident + "-" + arm
            group_start = utc()
            directory = root / prefix
            directory.mkdir(exist_ok=False)
            name = "amp-dory-real-" + uuid.uuid4().hex
            owned = False
            rows, history = [], []
            outcome = "action_budget_exhausted"
            syntax = bridge.FinishGuard()
            try:
                repair.docker("run", "-d", "--name", name, "--network", "none", "--cap-drop", "ALL",
                              "--security-opt", "no-new-privileges", "--pids-limit", "128",
                              "--memory", "4g", "--cpus", "2", "--entrypoint", "/bin/bash",
                              protocol["images"][ident], "-c", "sleep infinity")
                owned = True
                repair.docker("exec", "-w", "/testbed", name, "git", "reset", "--hard", issue["base_commit"])
                if repair.docker("exec", "-w", "/testbed", name, "git", "rev-parse", "HEAD").strip() != issue["base_commit"]:
                    raise ValueError("base mismatch")
                repair.docker("cp", str(repair.TOOL.resolve()), name + ":/tmp/amp_issue_tool.py")
                with (directory / "trace.jsonl").open("x", encoding="utf8") as trace:
                    for step in range(24):
                        if not syntax.action():
                            raise ValueError("action budget exhausted")
                        packet = guided_prompt(issue, history)
                        packet_sha = repair.fingerprint(packet)
                        request = directory / ("request-" + str(step) + ".json")
                        write(request, packet)
                        args = [str(amp.resolve()), "--request", str(request.resolve()), "--model", model,
                                "--effort", "high", "--prompt-tokens", "2304", "--timeout-ms", "120000"]
                        checked = subprocess.run([args[0], "validate", *args[1:], "--review"],
                                                 check=True, capture_output=True, text=True, encoding="utf8")
                        review = json.loads(checked.stdout)["review_sha256"]
                        context = {"run_id": run_id, "case": ident, "arm": arm,
                                   "step": step, "packet_sha256": packet_sha}
                        temp = root / "context.tmp"
                        temp.write_text(json.dumps(context), encoding="utf8")
                        temp.replace(root / "context.json")
                        begin = time.perf_counter()
                        proc = subprocess.run([args[0], "run", *args[1:], "--provider", provider,
                                "--review-sha256", review, "--once", str((directory / (str(step) + ".once")).resolve()),
                                "--no-telemetry"], capture_output=True, text=True, encoding="utf8", errors="replace")
                        elapsed = round((time.perf_counter() - begin) * 1000)
                        try:
                            response = json.loads(proc.stdout)
                        except ValueError:
                            response = {"status": "capture_failed"}
                        if not isinstance(response, dict):
                            response = {"status": "capture_failed"}
                        source = response.get("contribution", {}).get("text", "")
                        action, result = {}, {}
                        receipt = response.get("receipt") or {}
                        if (response.get("status") == "completed" and receipt.get("dispatch_count") == 1
                                and receipt.get("synthetic") is False and receipt.get("provider") == provider
                                and receipt.get("served_model") == model):
                            try:
                                action = json.loads(source)
                                if not isinstance(action, dict) or action.get("op") not in (
                                        "list", "read", "search", "replace", "create", "test", "finish"):
                                    raise ValueError("invalid action")
                                if action["op"] == "finish":
                                    decision = bridge.finish_result(syntax, repair.docker, repair.PYTHON, name)
                                    result = {"status": decision["status"]}
                                    if decision["status"] == "feedback":
                                        result["diagnostics"] = decision["errors"]
                                elif action["op"] in ("list", "read", "search", "replace", "create", "test") and (
                                        guidance_path(action)[1] is not None):
                                    result = {"error": "invalid repository path",
                                              "detail": guidance_path(action)[1]}
                                else:
                                    result = json.loads(repair.docker("exec", "-i", "-w", "/testbed", name,
                                        repair.PYTHON, "/tmp/amp_issue_tool.py", data=json.dumps(action), timeout=105))
                            except (ValueError, KeyError, subprocess.SubprocessError) as exc:
                                action, result = {}, {"error": type(exc).__name__}
                        receipt = response.get("receipt") or {}
                        identity_ok = (receipt.get("dispatch_count") == 1 and receipt.get("synthetic") is False
                                       and receipt.get("provider") == provider and receipt.get("served_model") == model)
                        if response.get("status") != "completed" or not identity_ok:
                            if response.get("status") == "completed":
                                category = dispatch_category({"status": "rejected", "code": "served_model_mismatch"}, proc.returncode)
                            else:
                                category = dispatch_category(response, proc.returncode)
                            result = {"dispatch_category": category}
                            source = ""
                            receipt = response.get("receipt") or {}
                            receipt = {"dispatch_count": receipt.get("dispatch_count")
                                       if type(receipt.get("dispatch_count")) is int else None}
                            response = {"status": category["status"], "receipt": receipt}
                        row = {"id": ident, "arm": arm, "step": step, "packet_sha256": packet_sha,
                               "source": source, "action": action, "result": result,
                               "status": response.get("status"), "receipt": response.get("receipt"),
                               "elapsed_ms": elapsed, "exit_code": proc.returncode}
                        trace.write(json.dumps(row, ensure_ascii=False) + "\n")
                        trace.flush()
                        receipt = row["receipt"] or {}
                        if (row["status"] != "completed" or receipt.get("dispatch_count") != 1
                                or receipt.get("synthetic") is not False or receipt.get("provider") != provider
                                or receipt.get("served_model") != model):
                            raise ValueError("dispatch failure or identity mismatch; no retry")
                        observed = {"run_id": run_id, "case": ident, "arm": arm,
                                    "packet_sha256": packet_sha, "captured_at": utc(),
                                    "route": gate.ROUTE if arm == "dory" else gate.LUNA_ROUTE,
                                    "model": gate.DORY if arm == "dory" else model}
                        if arm == "dory":
                            events = [json.loads(s) for s in (root / "dory-events.jsonl").read_text(encoding="utf8").splitlines()]
                            matched = [e for e in events if (e["run_id"], e["case"], e["arm"], e["step"])
                                       == (run_id, ident, arm, step)]
                            if len(matched) != 1 or matched[0]["packet_sha256"] != packet_sha or matched[0]["model"] != gate.DORY:
                                raise ValueError("runtime event mismatch")
                            observed["captured_at"] = matched[0]["captured_at"]
                        rows.append(observed)
                        history.append(row)
                        if action.get("op") == "finish" and result.get("status") == "blocked":
                            outcome = "feedback_limit_exhausted"
                            break
                        if action.get("op") == "finish" and result.get("status") == "accept":
                            outcome = "accepted"
                            break
                diff = repair.docker("exec", "-w", "/testbed", name, "git", "-c", "core.fileMode=false",
                                     "diff", "--binary", "HEAD")
                patch = directory / "patch.diff"
                patch.write_text(diff, encoding="utf8", newline="\n")
            finally:
                if owned:
                    repair.docker("rm", "-f", name)
            runtime = directory / "runtime.json"
            identity = ({"sha256": gate.DORY, "architecture": "dory2", "loops": 4, "route": gate.ROUTE}
                        if arm == "dory" else {"served_model": model, "provider": provider, "route": gate.LUNA_ROUTE})
            observation = {"run_id": run_id, "case": ident, "arm": arm, "captured_at": utc(),
                           "identity": identity, "receipts": rows}
            if arm == "dory":
                observation["startup_evidence"] = {"server_log": ref(root / "startup-evidence.log", root),
                                                  "gguf_guard": ref(root / "gguf-guard.json", root)}
            write(runtime, observation)
            capture = directory / "capture.json"
            write(capture, {"run_id": run_id, "case": ident, "arm": arm, "captured_at": utc(),
                            **identity, "receipts": rows, "runtime_log": ref(runtime, root)})
            att = directory / "attestation.json"
            tracepath = directory / "trace.jsonl"
            write(att, {"run_id": run_id, "case": ident, "arm": arm, "captured_at": utc(),
                        "trace_sha256": gate.sha(tracepath), "patch_sha256": gate.sha(patch),
                        "capture": ref(capture, root)})
            groups.append({"run_id": run_id, "case": ident, "arm": arm, "started": group_start,
                           "outcome": outcome, "ended": utc(), "trace": ref(tracepath, root), "patch": ref(patch, root),
                           "attestation": ref(att, root)})
            predictions[arm].append({"instance_id": ident, "model_name_or_path": arm, "model_patch": diff})
            print(ident, arm, "completed", len(rows), "calls", flush=True)
    for arm, values in predictions.items():
        with (root / (arm + ".predictions")).open("x", encoding="utf8") as f:
            for value in values:
                f.write(json.dumps(value, ensure_ascii=False) + "\n")
    write(root / "manifest.json", {"run_id": run_id, "started": started, "ended": utc(),
          "cases": protocol["eligible"], "protocol_sha256": gate.sha(Path(__file__).with_name("protocol.json")),
          "prompts_sha256": protocol["prompts_sha256"], "calls_per_arm": 24,
          "dataset": ref(root / "grader-dataset.json", root), "groups": groups})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--private", type=Path, required=True)
    p.add_argument("--amp", type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if not a.execute:
        p.error("explicit --execute required")
    run(a.private.resolve(), a.amp)
