"""Fresh paired Astra-versus-4B benchmark. Live dispatch is never used in CI."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
TASKS = ROOT / "tasks.jsonl"
RUNS = ROOT / "runs"
SEED = 2026122080
MODEL = "gemma4:e4b"
MODEL_DIGEST = "dc35e8d9c606"
AMP_EXE = "amp"
EVALUATION_EXCLUDED = {"novel/routing-00", "novel/routing-11", "novel/routing-12",
                       "novel/routing-13", "novel/debug-01"}


def _task(task_id: str, group: str, category: str, prompt: str, expected: dict) -> dict:
    return {"task_id": task_id, "group": group, "category": category,
            "prompt": prompt, "expected": expected}


def build_tasks() -> list[dict]:
    rng = random.Random(SEED)
    tasks: list[dict] = []

    # Twelve separately specified invented routing systems. The first was
    # exposed in the rejected pilot; the last is reserved for the clean smoke.
    for i in range(14):
        stations = [f"S{i}{j}" for j in range(6)]
        labels = rng.sample(["moss", "opal", "reed", "salt", "ink", "ash", "cork", "brass"], 4)
        costs = [rng.randrange(3, 31) for _ in stations]
        capacities = [rng.randrange(2, 9) for _ in stations]
        threshold = rng.randrange(4, 10)
        reserve = rng.choice(labels)
        required = rng.sample(labels, 2)
        eligible = [(costs[j], stations[j]) for j in range(6)
                    if capacities[j] >= threshold and set(required) <= set(rng.sample(labels, 3))]
        # Use explicit station tags so the answer is deterministic and auditable.
        tags = [rng.sample(labels, rng.randrange(2, 5)) for _ in stations]
        eligible = [(costs[j], stations[j]) for j in range(6)
                    if capacities[j] >= threshold and set(required) <= set(tags[j]) and reserve not in tags[j]]
        answer = min(eligible)[1] if eligible else "NO_ROUTE"
        rows = [{"station": stations[j], "toll": costs[j], "slots": capacities[j], "tags": tags[j]} for j in range(6)]
        prompt = (f"A newly invented courier protocol uses these rules: choose a station whose slots are at least {threshold}, "
                  f"whose tags include both {required[0]} and {required[1]}, and whose tags exclude reserved tag {reserve}. "
                  f"Minimize toll; on ties choose the station ID that comes first alphabetically. Return JSON only as "
                  f"{{\"route_id\":\"ID or NO_ROUTE\"}}. Stations: {json.dumps(rows, separators=(',', ':'))}")
        tasks.append(_task(f"novel/routing-{i:02d}", "unfamiliar", "invented_spec", prompt, {"route_id": answer}))

    # Ten debugging cases with distinct fictional API contracts and symptoms.
    bug_fixtures = [
        ("Ledger.fold", "adds each event before checking its timestamp", "reject events older than the current watermark before applying them", "old event corrupts the balance"),
        ("Cache.peek", "refreshes the expiry clock on every read", "return the cached value without changing its expiry", "frequent reads keep stale data alive"),
        ("Queue.take", "removes the item before its lease is recorded", "record the lease atomically before removal", "a crash loses the job"),
        ("Map.join", "joins on display names after lowercasing", "join on immutable account keys", "two people with same display name merge"),
        ("Window.close", "uses end < now for an exclusive deadline", "close when now is greater than or equal to the exclusive deadline", "an item is accepted at the exact cutoff"),
        ("Blob.copy", "copies metadata after publishing the destination", "write metadata before publishing the destination", "readers see an incomplete object"),
        ("Retry.send", "reuses an expired idempotency key", "mint a new key after the server's retention period", "a later request is silently discarded"),
        ("Tree.prune", "tests only the immediate child count", "prune based on the count of all live descendants", "a large subtree is removed"),
        ("Meter.roll", "resets the counter before persisting the prior window", "persist the prior window then reset", "the last interval disappears after restart"),
        ("Auth.scope", "accepts a token if any requested scope matches", "require every requested scope to be present", "partial authorization is accepted"),
        ("Index.compact", "rewrites live offsets before the replacement index is durable", "persist and verify the replacement index before atomically switching the active pointer", "a crash leaves records pointing to missing bytes"),
    ]
    for i, (api, bug, fix, symptom) in enumerate(bug_fixtures):
        labels = rng.sample(["C", "F", "H", "K"], 4)
        fix_labels = rng.sample(["M", "P", "R", "T"], 4)
        causes = [bug, "the service reads a display-only field instead of its stable record key",
                  "the operation has no reproducible time source", "the status is logged after the response"]
        fixes = [fix, "add another retry without changing the operation order",
                 "increase the timeout while preserving the current state transition", "silence the symptom in the monitoring rule"]
        cause_options = [{"id": labels[j], "diagnosis": causes[j]} for j in range(4)]
        fix_options = [{"id": fix_labels[j], "change": fixes[j]} for j in range(4)]
        prompt = (f"Unfamiliar service incident. Contract: {api} must preserve its documented invariant. Observed symptom: {symptom}. "
                  f"Choose the diagnosis that best matches the incident and the smallest safe correction. Return JSON only as "
                  f"{{\"cause_id\":\"choice ID\",\"fix_id\":\"choice ID\"}}. Diagnoses={json.dumps(cause_options,separators=(',',':'))}; "
                  f"Corrections={json.dumps(fix_options,separators=(',',':'))}.")
        task = _task(f"novel/debug-{i:02d}", "unfamiliar", "root_cause", prompt,
                     {"cause_id": labels[0], "fix_id": fix_labels[0]})
        task["leakage_terms"] = [bug, fix]
        tasks.append(task)

    # Ten document packs each define a fresh protocol and require a grounded join.
    for i in range(10):
        assets = [f"A{i}{j}" for j in range(4)]
        users = [f"U{i}{j}" for j in range(4)]
        chosen = rng.randrange(4)
        owner = rng.randrange(4)
        zone = rng.choice(["north", "south", "east", "west"])
        groups = ["quartz", "willow", "cinder", "lumen"]
        user_rows = [{"user": users[j], "group": groups[rng.randrange(4)], "active": False} for j in range(4)]
        user_rows[owner] = {"user": users[owner], "group": groups[chosen], "active": True}
        asset_rows = [{"asset": assets[j], "owner": users[owner if j == chosen else rng.choice([u for u in range(4) if u != owner])], "zone": rng.choice([z for z in ["north", "south", "east", "west"] if z != zone])} for j in range(4)]
        asset_rows[chosen] = {"asset": assets[chosen], "owner": users[owner], "zone": zone}
        mgr_group = groups[chosen]
        manager = f"M{i}{chosen}"
        prompt = (f"Three unfamiliar internal notes define access: only active users may hold an asset; an asset is eligible only in zone {zone}; "
                  f"the asset owner's group must match the manager's group. Find the eligible asset and its manager. "
                  f"Return JSON {{\"asset\":string,\"manager\":string}} or both fields \"NONE\" if no match. "
                  f"Assets={json.dumps(asset_rows,separators=(',',':'))}; Users={json.dumps(user_rows,separators=(',',':'))}; "
                  f"Managers={json.dumps([{'manager': f'M{i}{j}', 'group': groups[j]} for j in range(4)],separators=(',',':'))}.")
        tasks.append(_task(f"novel/docs-{i:02d}", "unfamiliar", "unfamiliar_docs", prompt,
                           {"asset": assets[chosen], "manager": manager}))

    # Ten new planning problems with per-task policy and a hidden exact plan.
    for i in range(10):
        jobs = []
        for j in range(5):
            jobs.append({"id": f"J{i}{j}", "minutes": rng.randrange(2, 10), "value": rng.randrange(4, 22),
                         "requires": rng.choice(["copper", "silver", "none"]), "deadline": rng.randrange(8, 24)})
        capacity = rng.randrange(13, 25)
        tool = rng.choice(["copper", "silver"])
        candidates = [x for x in jobs if x["minutes"] <= x["deadline"] and x["minutes"] <= capacity
                      and x["requires"] in ("none", tool)]
        # One-job schedule; maximize value, then shorter duration, then lexical ID.
        winner = min(candidates, key=lambda x: (-x["value"], x["minutes"], x["id"])) if candidates else None
        prompt = (f"A one-slot crew has {capacity} minutes and only the {tool} tool. A job is feasible when its duration fits both crew capacity "
                  f"and its own deadline; it must require no tool or the available tool. Choose one feasible job maximizing value, then minimizing "
                  f"minutes, then lexical ID. Return {{\"job_id\":string or \"NONE\"}}. Jobs={json.dumps(jobs,separators=(',',':'))}.")
        tasks.append(_task(f"novel/plan-{i:02d}", "unfamiliar", "planning", prompt,
                           {"job_id": winner["id"] if winner else "NONE"}))

    # Ten novel-rule transfer tests. Each states a made-up rule before application.
    for i in range(10):
        values = [rng.randrange(5, 90) for _ in range(7)]
        divisor = rng.randrange(3, 8)
        offset = rng.randrange(2, 12)
        direction = rng.choice(["above", "below"])
        selected = [v for v in values if v % divisor == offset % divisor and (v > 40 if direction == "above" else v < 50)]
        ans = sum(selected) + len(selected) * offset
        prompt = (f"Apply the newly defined Brindle rule. Keep values whose remainder after division by {divisor} equals {offset % divisor} "
                  f"and that are {direction} the threshold ({40 if direction == 'above' else 50}). For each kept value add {offset}; then sum. "
                  f"Return JSON {{\"total\":integer,\"kept\":[integers in original order]}}. Values={values}.")
        tasks.append(_task(f"novel/transfer-{i:02d}", "unfamiliar", "novel_rule", prompt,
                           {"total": ans, "kept": selected}))

    # Ten design judgments over bespoke failure budgets and constraints.
    for i in range(10):
        failure = rng.choice(["duplicate charge", "lost update", "stale permission", "partial publish"])
        constraint = rng.choice(["must work offline", "cannot add a database", "must keep the public API", "may add one durable field"])
        fixes = {"duplicate charge": "deduplicate retries using a durable operation key",
                 "lost update": "use a version check and retry the write after a conflict",
                 "stale permission": "recheck authorization at the commit boundary",
                 "partial publish": "stage all files then atomically switch the published pointer"}
        options = [
            {"id": "P", "proposal": f"retry every failed call; {constraint}", "risk": failure},
            {"id": "Q", "proposal": f"{fixes[failure]}; {constraint}", "risk": "none"},
            {"id": "R", "proposal": f"increase the timeout and keep the existing write sequence; {constraint}", "risk": failure},
        ]
        prompt = (f"A fictional service must prevent {failure}. Binding deployment constraint: {constraint}. Choose the smallest proposal that prevents "
                  f"the named failure while respecting the constraint. Return JSON {{\"proposal_id\":\"P\"}}. "
                  f"Proposals={json.dumps(options,separators=(',',':'))}. A proposal marked with the named risk does not solve the incident.")
        tasks.append(_task(f"novel/design-{i:02d}", "unfamiliar", "design_judgment", prompt,
                           {"proposal_id": "Q"}))

    # Twenty familiar controls with independently randomized values.
    for i in range(20):
        values = [rng.randrange(2, 60) for _ in range(6)]
        target = rng.randrange(5, 20)
        prompt = (f"From {values}, return the largest value below {target * 3} that is divisible by {target % 7 + 2}. "
                  f"Return JSON {{\"value\":integer or \"NONE\"}}.")
        candidates = [v for v in values if v < target * 3 and v % (target % 7 + 2) == 0]
        tasks.append(_task(f"control/basic-{i:02d}", "familiar_control", "basic_lookup", prompt,
                           {"value": max(candidates) if candidates else "NONE"}))

    assert len(tasks) == 85, len(tasks)
    return tasks


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def task_bytes(tasks: list[dict]) -> bytes:
    return "".join(canonical(x) + "\n" for x in tasks).encode()


def save_tasks() -> None:
    tasks = build_tasks()
    TASKS.parent.mkdir(parents=True, exist_ok=True)
    TASKS.write_bytes(task_bytes(tasks))
    print(f"tasks={len(tasks)} sha256={hashlib.sha256(TASKS.read_bytes()).hexdigest()}")


def read_tasks() -> list[dict]:
    return [json.loads(line) for line in TASKS.read_text(encoding="utf-8").splitlines() if line.strip()]


def parse_answer(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else None
    except json.JSONDecodeError:
        return None


def grade(task: dict, text: str) -> bool:
    return parse_answer(text) == task["expected"]


def call_ok(call: dict, model: str, local: bool = False) -> bool:
    result = call.get("result", {})
    receipt = result.get("receipt", {})
    expected_exit = {"completed": 0, "insufficient": 2}.get(result.get("status"))
    if (result.get("status") not in ("completed", "insufficient")
            or call.get("exit_code") != expected_exit
            or result.get("receipt_write_failed") is True
            or receipt.get("served_model") != model
            or receipt.get("dispatch_count") != 1
            or receipt.get("synthetic") is not False):
        return False
    if not local:
        return receipt.get("provider") == "codex"
    context = call.get("runtime_context", {})
    return (receipt.get("provider") == "ollama"
            and context.get("name") == model
            and context.get("context_length") == 8192
            and str(context.get("digest", "")).startswith(MODEL_DIGEST))


def call_text(call: dict) -> str:
    return call.get("result", {}).get("contribution", {}).get("text", "")


def expected_strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for child in value.values() for text in expected_strings(child)]
    if isinstance(value, list):
        return [text for child in value for text in expected_strings(child)]
    return []


def hint_leaks(task: dict, hint: str) -> bool:
    if parse_answer(hint) == task["expected"]:
        return True
    lowered = hint.casefold()
    for answer in expected_strings(task["expected"]):
        if answer in {"NONE", "NO_ROUTE"}:
            if re.search(rf"(?<![A-Za-z]){re.escape(answer)}(?![A-Za-z])", hint):
                return True
        elif len(answer) >= 2 and answer.casefold() in lowered:
            return True
    return any(len(term) >= 8 and term.casefold() in lowered for term in task.get("leakage_terms", []))


def percentile(sorted_values: list[float], fraction: float) -> float:
    position = (len(sorted_values) - 1) * fraction
    low = int(position)
    high = min(low + 1, len(sorted_values) - 1)
    return sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (position - low)


def paired_stats(rows: list[tuple[bool, bool]], seed: int = SEED) -> dict:
    if not rows:
        return {"n": 0}
    wins = sum(b and not a for a, b in rows)
    losses = sum(a and not b for a, b in rows)
    differences = [int(b) - int(a) for a, b in rows]
    rng = random.Random(seed)
    boot = sorted(sum(rng.choice(differences) for _ in differences) / len(differences) for _ in range(10000))
    return {"n": len(rows), "wins": wins, "losses": losses, "ties": len(rows) - wins - losses,
            "absolute_delta": sum(differences) / len(rows),
            "bootstrap_95pct": [percentile(boot, .025), percentile(boot, .975)]}


def amp_packet(task: dict, mode: str, previous: str | None = None, hint: str | None = None) -> dict:
    task_text = task["prompt"]
    if mode == "hint":
        goal = ("Give one brief diagnostic hint for the task below. Do not provide any final value, selected ID, completed output, "
                "JSON answer, solution code, or worked calculation. State only a general rule/check to apply.\n\n" + task_text)
    elif mode == "astra_direct":
        goal = "What exact JSON object satisfies the following task? Return only that JSON object.\n\n" + task_text
    elif mode == "4b_revise":
        goal = ("Check the previous answer against the original task and return a corrected JSON object only.\nTASK:\n" + task_text
                + "\nPREVIOUS ANSWER:\n" + (previous or ""))
    elif mode == "4b_with_hint":
        goal = ("Solve the task and return only the requested JSON object. The following hint may help, but check it against the task.\nHINT:\n"
                + (hint or "") + "\nTASK:\n" + task_text)
    else:
        goal = "Solve the following task. Return only the requested JSON object.\n\n" + task_text
    return {"schema_version": 1, "operation": "ask", "goal": goal, "payload": {}}


def invoke(packet: dict, provider: str, model: str, case_id: str, mode: str,
           once_namespace: str = "2026-12-20-4b-unseen-v2") -> dict:
    command = [AMP_EXE, "run", "--provider", provider, "--request", "-", "--model", model,
               "--context", "8192", "--answer", "512", "--json"]
    if provider == "codex":
        from os import environ
        note_root = (Path(environ["USERPROFILE"]) / ".codex/project-notes/053b3cf97581d0ac8671"
                     / "tasks" / once_namespace / "once")
        note_root.mkdir(parents=True, exist_ok=True)
        marker_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{case_id}-{mode}")
        marker = note_root / f"{marker_name}.once"
        validation = subprocess.run([AMP_EXE, "validate", "--request", "-", "--review", "--model", model,
                                     "--context", "8192", "--answer", "512"],
                                    input=canonical(packet), text=True, encoding="utf-8", errors="replace",
                                    capture_output=True, timeout=30)
        reviewed = json.loads(validation.stdout)
        if validation.returncode or not reviewed.get("valid") or reviewed.get("model") != model:
            return {"exit_code": validation.returncode, "result": {"status": "validation_failed", "detail": reviewed}}
        if marker.exists():
            return {"exit_code": 4, "result": {"status": "once_marker_preexisting_uncertain",
                    "code": "once_marker_exists", "receipt": {"dispatch_count": None, "outcome": "uncertain"}}}
        command.extend(["--review-sha256", reviewed["review_sha256"], "--once", str(marker)])
    start = time.monotonic()
    try:
        proc = subprocess.run(command, input=canonical(packet), text=True, encoding="utf-8", errors="replace",
                              capture_output=True, timeout=150)
    except subprocess.TimeoutExpired as exc:
        return {"exit_code": 124, "elapsed_seconds": round(time.monotonic() - start, 3),
                "result": {"status": "timeout_dispatch_uncertain", "stdout": exc.stdout, "stderr": exc.stderr}}
    elapsed = time.monotonic() - start
    try:
        body = json.loads(proc.stdout or "")
    except json.JSONDecodeError:
        body = {"status": "invalid_cli_json", "stdout": proc.stdout, "stderr": proc.stderr}
    result = {"exit_code": proc.returncode, "elapsed_seconds": round(elapsed, 3), "result": body}
    if provider == "ollama" and body.get("status") in ("completed", "insufficient"):
        result["runtime_context"] = live_context(model)
    return result


def live_context(model: str) -> dict:
    try:
        with urlopen("http://127.0.0.1:11434/api/ps", timeout=5) as response:
            payload = json.load(response)
    except Exception as error:  # record missing evidence instead of accepting requested context.
        return {"error": type(error).__name__}
    match = next((entry for entry in payload.get("models", [])
                  if entry.get("name") == model or entry.get("model") == model), None)
    if match is None:
        return {"error": "model_not_in_api_ps", "models": [entry.get("name") for entry in payload.get("models", [])]}
    return {"name": match.get("name"), "model": match.get("model"), "digest": match.get("digest"),
            "context_length": match.get("context_length"), "size_vram": match.get("size_vram"), "size": match.get("size")}


def run(limit: int | None = None, output: str = "paired", start: int = 0, end: int | None = None,
        exclude: set[str] | None = None) -> None:
    tasks = [task for task in read_tasks()[start:end] if task["task_id"] not in (exclude or set())]
    suite_hash = hashlib.sha256(TASKS.read_bytes()).hexdigest()
    if limit is not None:
        tasks = tasks[:limit]
    RUNS.mkdir(exist_ok=True)
    out_path = RUNS / f"{output}.jsonl"
    existing = {}
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                existing[row["task_id"]] = row
    with out_path.open("a", encoding="utf-8") as out:
        for task in tasks:
            record = existing.get(task["task_id"], {"task_id": task["task_id"], "group": task["group"],
                      "category": task["category"], "model": MODEL, "model_digest_expected": MODEL_DIGEST,
                      "suite_sha256": suite_hash})
            arms_order = ["direct", "extra_local", "astra_hint", "astra_direct"]
            task_seed = int.from_bytes(hashlib.sha256(task["task_id"].encode()).digest()[:4], "little")
            random.Random(SEED + task_seed).shuffle(arms_order)
            record["arm_order"] = arms_order

            def checkpoint() -> None:
                out.write(canonical(record) + "\n")
                out.flush()
                existing[task["task_id"]] = dict(record)

            for arm in arms_order:
                if arm in record and arm not in ("extra_local", "astra_hint"):
                    continue
                if arm == "direct":
                    record[arm] = invoke(amp_packet(task, "direct"), "ollama", MODEL, task["task_id"], arm)
                    checkpoint()
                elif arm == "extra_local":
                    record.setdefault(arm, {})
                    checkpoint()
                    if "first" not in record[arm]:
                        record[arm]["first"] = invoke(amp_packet(task, "direct"), "ollama", MODEL, task["task_id"], arm + "-first")
                        checkpoint()
                    if "second" not in record[arm]:
                        first_text = call_text(record[arm]["first"])
                        record[arm]["second"] = invoke(amp_packet(task, "4b_revise", first_text), "ollama", MODEL, task["task_id"], arm + "-second")
                        checkpoint()
                elif arm == "astra_hint":
                    record.setdefault(arm, {})
                    checkpoint()
                    if "hint_call" not in record[arm]:
                        record[arm]["hint_call"] = invoke(amp_packet(task, "hint"), "codex", "gpt-6.3-astra", task["task_id"], arm)
                        checkpoint()
                    if "answer_call" not in record[arm]:
                        hint = call_text(record[arm]["hint_call"])
                        record[arm]["answer_call"] = invoke(amp_packet(task, "4b_with_hint", hint=hint), "ollama", MODEL, task["task_id"], arm + "-4b")
                        checkpoint()
                else:
                    record[arm] = invoke(amp_packet(task, "astra_direct"), "codex", "gpt-6.3-astra", task["task_id"], arm)
                    checkpoint()
                print(task["task_id"], arm, flush=True)


def score() -> None:
    tasks = {task["task_id"]: task for task in read_tasks()}
    latest = {}
    for line in (RUNS / "paired.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            latest[row["task_id"]] = row
    rows = list(latest.values())
    expected_ids = set(tasks) - EVALUATION_EXCLUDED
    if set(latest) != expected_ids:
        raise SystemExit(f"coverage mismatch: expected {len(expected_ids)}, observed {len(latest)}; "
                         f"missing={sorted(expected_ids - set(latest))[:5]}, unexpected={sorted(set(latest) - expected_ids)[:5]}")
    suite_hash = hashlib.sha256(TASKS.read_bytes()).hexdigest()
    if any(row.get("suite_sha256") != suite_hash for row in rows):
        raise SystemExit("run rows do not match the frozen task hash")
    arms = {name: {"ok": 0, "n": 0} for name in ("direct", "extra_local", "astra_hint", "astra_direct")}
    paired = {group: {"direct_vs_hint": [], "extra_local_vs_hint": [], "direct_vs_astra": []}
              for group in ("all", "unfamiliar", "familiar_control")}
    subgroup = {group: {arm: [] for arm in arms} for group in paired}
    categories = {category: {arm: [] for arm in arms} for category in sorted({t["category"] for t in tasks.values()})}
    leaked = 0
    astra_usage = {"hint": {"tokens": 0, "seconds": 0.0}, "direct": {"tokens": 0, "seconds": 0.0}}
    integrity = Counter()
    statuses = Counter()
    for row in rows:
        task = tasks[row["task_id"]]
        direct = row.get("direct", {})
        first = row.get("extra_local", {}).get("first", {})
        second = row.get("extra_local", {}).get("second", {})
        hint_call = row.get("astra_hint", {}).get("hint_call", {})
        helped_call = row.get("astra_hint", {}).get("answer_call", {})
        astra = row.get("astra_direct", {})
        calls = ((direct, MODEL, True), (first, MODEL, True), (second, MODEL, True),
                 (hint_call, "gpt-6.3-astra", False), (helped_call, MODEL, True), (astra, "gpt-6.3-astra", False))
        for call, model, local in calls:
            status = call.get("result", {}).get("status", "missing")
            statuses[status] += 1
            integrity["calls"] += 1
            if call_ok(call, model, local):
                integrity["accepted"] += 1
            else:
                integrity["rejected"] += 1
        leakage = hint_leaks(task, call_text(hint_call))
        leaked += leakage
        for kind, call in (("hint", hint_call), ("direct", row.get("astra_direct", {}))):
            receipt = call.get("result", {}).get("receipt", {})
            astra_usage[kind]["tokens"] += (receipt.get("input_tokens") or 0) + (receipt.get("output_tokens") or 0)
            astra_usage[kind]["seconds"] += (receipt.get("elapsed_ms") or 0) / 1000
        texts = {
            "direct": call_text(direct) if call_ok(direct, MODEL, True) else "",
            "extra_local": call_text(second) if call_ok(first, MODEL, True) and call_ok(second, MODEL, True) else "",
            "astra_hint": call_text(helped_call) if call_ok(hint_call, "gpt-6.3-astra") and call_ok(helped_call, MODEL, True) and not leakage else "",
            "astra_direct": call_text(astra) if call_ok(astra, "gpt-6.3-astra") else "",
        }
        outcomes = {}
        for name, text in texts.items():
            arms[name]["n"] += 1
            outcomes[name] = grade(task, text)
            arms[name]["ok"] += outcomes[name]
            subgroup["all"][name].append(outcomes[name])
            subgroup[row["group"]][name].append(outcomes[name])
            categories[row["category"]][name].append(outcomes[name])
        for group in ("all", row["group"]):
            paired[group]["direct_vs_hint"].append((outcomes["direct"], outcomes["astra_hint"]))
            paired[group]["extra_local_vs_hint"].append((outcomes["extra_local"], outcomes["astra_hint"]))
            paired[group]["direct_vs_astra"].append((outcomes["direct"], outcomes["astra_direct"]))
    by_group = {group: {name: {"ok": sum(values), "n": len(values),
                              "rate": sum(values) / len(values) if values else None}
                        for name, values in items.items()} for group, items in subgroup.items()}
    by_category = {category: {name: {"ok": sum(values), "n": len(values),
                                     "rate": sum(values) / len(values) if values else None}
                              for name, values in items.items()} for category, items in categories.items()}
    gap_closed = {}
    for group, metrics in by_group.items():
        direct = metrics["direct"]["rate"]
        assisted = metrics["astra_hint"]["rate"]
        frontier = metrics["astra_direct"]["rate"]
        gap = frontier - direct if direct is not None and frontier is not None else None
        gain = assisted - direct if direct is not None and assisted is not None else None
        gap_closed[group] = {"absolute_frontier_gap": gap,
                             "fraction_closed": gain / gap if gap and gap > 0 else None,
                             "gain_over_4b": gain}
    added_hint = by_group["all"]["astra_hint"]["ok"] - by_group["all"]["direct"]["ok"]
    added_frontier = by_group["all"]["astra_direct"]["ok"] - by_group["all"]["direct"]["ok"]
    for kind, added in (("hint", added_hint), ("direct", added_frontier)):
        astra_usage[kind]["additional_completions_vs_direct"] = added
        astra_usage[kind]["tokens_per_additional_completion"] = astra_usage[kind]["tokens"] / added if added > 0 else None
        astra_usage[kind]["seconds_per_additional_completion"] = astra_usage[kind]["seconds"] / added if added > 0 else None
    result = {"suite_sha256": hashlib.sha256(TASKS.read_bytes()).hexdigest(), "rows": len(rows),
              "hint_leaks": leaked, "arms": {name: {**item, "rate": item["ok"] / item["n"] if item["n"] else None}
                                                for name, item in arms.items()},
              "by_group": by_group, "by_category": by_category, "frontier_gap_closed": gap_closed,
              "astra_usage": astra_usage, "integrity": {**integrity, "statuses": dict(statuses)},
              "paired": {group: {name: paired_stats(items) for name, items in comps.items()}
                         for group, comps in paired.items()}}
    (RUNS / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("prepare", "check", "run", "score"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int)
    parser.add_argument("--output", default="paired")
    parser.add_argument("--amp-path", default="amp")
    parser.add_argument("--exclude", default="")
    args = parser.parse_args()
    if args.command == "prepare":
        save_tasks()
    elif args.command == "check":
        generated = build_tasks()
        saved = read_tasks()
        assert task_bytes(saved) == task_bytes(generated), "task file differs from frozen generator"
        assert len(saved) == 85 and len({t['task_id'] for t in saved}) == 85
        assert sum(t["group"] == "unfamiliar" for t in saved) == 65
        assert sum(t["group"] == "familiar_control" for t in saved) == 20
        assert EVALUATION_EXCLUDED <= {task["task_id"] for task in saved}
        scored = [task for task in saved if task["task_id"] not in EVALUATION_EXCLUDED]
        assert len(scored) == 80
        assert sum(task["group"] == "unfamiliar" for task in scored) == 60
        assert sum(task["group"] == "familiar_control" for task in scored) == 20
        assert all(sum(task["category"] == category for task in scored) == 10
                   for category in {task["category"] for task in scored if task["group"] == "unfamiliar"})
        assert all(grade(task, canonical(task["expected"])) for task in saved)
        assert all(not grade(task, "{}") for task in saved)
        print(f"PASS tasks={len(saved)} sha256={hashlib.sha256(TASKS.read_bytes()).hexdigest()}")
    elif args.command == "run":
        global AMP_EXE
        AMP_EXE = args.amp_path
        run(args.limit, args.output, args.start, args.end,
            set(args.exclude.split(",")) if args.exclude else set())
    else:
        score()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
