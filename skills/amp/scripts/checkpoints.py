"""Offline AMP checkpoint decisions and task-local append-only evidence history."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys

KINDS = ("decomposition", "taste", "commitment", "recovery", "acceptance")
HEX = re.compile(r"[0-9a-f]{64}")
TASK = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}")
FILE = "checkpoints.jsonl"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def checked_file(ref):
    require(isinstance(ref, dict) and set(ref) == {"path", "sha256"}, "invalid file reference")
    path = Path(ref["path"])
    require(path.is_absolute() and isinstance(ref["sha256"], str) and HEX.fullmatch(ref["sha256"]),
            "absolute path and SHA-256 required")
    require(path.is_file() and digest(path) == ref["sha256"], "missing or changed file: " + str(path))
    return path


def check_event(e):
    require(isinstance(e, dict), "event must be an object")
    require(nonempty(e.get("id")) and nonempty(e.get("problem")) and e.get("kind") in KINDS,
            "id, kind and stable problem required")
    require(nonempty(e.get("choice")), "choice required")
    require(isinstance(e.get("evidence", {}), dict), "evidence must map absolute paths to hashes")
    require(type(e.get("material")) is bool, "explicit material judgment required")
    if e["kind"] == "taste":
        require(type(e.get("delegated")) is bool, "explicit delegated judgment required")
    if e["kind"] == "recovery":
        require(all(type(e.get(k)) is bool for k in ("related", "negligible", "sol_failed", "consequential"))
                and "failures" in e and "minutes" in e, "explicit recovery observations required")
        require(not e["failures"] or nonempty(e.get("attempt")), "failed recovery needs stable attempt ID")
    for key in ("material", "delegated", "related", "negligible", "sol_failed", "consequential", "explicit"):
        require(key not in e or type(e[key]) is bool, "invalid " + key)
    require(type(e.get("failures", 0)) is int and e.get("failures", 0) >= 0, "invalid failures")
    minutes = e.get("minutes", 0)
    require(type(minutes) in (int, float) and math.isfinite(minutes) and minutes >= 0, "invalid minutes")
    for path, sha in e.get("evidence", {}).items():
        require(isinstance(path, str) and Path(path).is_absolute() and isinstance(sha, str)
                and HEX.fullmatch(sha), "invalid evidence hash")


def evidence_check(e):
    require(bool(e.get("evidence")), "checkpoint needs hashed triggering evidence")
    for path, sha in e.get("evidence", {}).items():
        checked_file({"path": path, "sha256": sha})


def event_hash(e):
    fields = {k: v for k, v in e.items() if k not in ("receipt", "unlock")}
    return hashlib.sha256(json.dumps(fields, sort_keys=True, separators=(",", ":")).encode()).hexdigest()




def model_matches(binding, receipt, tier):
    provider = binding.get("provider")
    models = {("codex", "routine"): {"gpt-6.2-sol"},
              ("codex", "strong"): {"gpt-6.3-astra"},
              ("openai-api", "routine"): {"gpt-6.2-sol", "gpt-6-luna"},
              ("openai-api", "strong"): {"gpt-6.3-astra"}}
    model = binding.get("model")
    if model not in models.get((provider, tier), set()) or receipt.get("provider") != provider:
        return False
    if receipt.get("profile", {}).get("model") != model:
        return False
    served = receipt.get("served_model")
    if served == model:
        return True
    # The native API can return a dated version of the requested model.
    return (provider == "openai-api" and isinstance(served, str)
            and re.fullmatch(re.escape(model) + r"-[0-9]{4}-[0-9]{2}-[0-9]{2}", served) is not None)


def dispatch_log(response):
    require(response.name.endswith(".response.json"), "invalid response filename")
    path = response.with_name(response.name[:-len(".response.json")] + ".jsonl")
    rows = path.read_text(encoding="utf-8").splitlines()
    require(len(rows) == 1, "expected one persisted dispatch receipt")
    return json.loads(rows[0])


def retained_insufficient(binding_path, task, events, root):
    """Validate a spent dispatch without treating it as usable advice."""
    binding = json.loads(binding_path.read_text(encoding="utf-8"))
    require(binding.get("task_id") == task and binding.get("tier") in ("routine", "strong"),
            "invalid spent binding")
    matches = [row for row in events if event_hash(row["event"]) == binding.get("event_sha256")
               and row["decision"]["status"] == "CONSULT_REQUIRED"
               and row["decision"]["tier"] == binding["tier"]]
    require(matches, "spent binding has no matching recorded checkpoint")
    e = matches[-1]["event"]
    response = binding_path.with_name(binding_path.name[:-len(".binding.json")] + ".json")
    require(response.name.endswith(".response.json"), "invalid spent response name")
    marker_name = binding.get("marker", "")
    require(re.fullmatch(r"consultation\.(0[1-9]|1[0-9]|20)\.once", marker_name), "invalid spent marker")
    marker = root / marker_name
    request_path = response.with_suffix(".request.json")
    require(binding.get("response_sha256") == digest(response)
            and binding.get("request_sha256") == digest(request_path), "spent evidence changed")
    request = json.loads(request_path.read_bytes())
    require(e["problem"] in " ".join([request.get("goal", ""), *request.get("evidence", [])]),
            "spent request mismatch")
    data = json.loads(response.read_text(encoding="utf-8"))
    receipt = data.get("receipt", {})
    rid = data.get("receipt_id")
    require(data.get("schema_version") == 1 and data.get("status") == "insufficient"
            and data.get("operation") == "ask" and data.get("receipt_write_failed") is False
            and nonempty(rid) and binding.get("receipt_id") == rid
            and receipt == dispatch_log(response) and receipt.get("receipt_id") == rid
            and receipt.get("operation") == "ask" and receipt.get("outcome") == "insufficient"
            and receipt.get("synthetic") is False
            and type(receipt.get("dispatch_count")) is int and receipt["dispatch_count"] == 1
            and model_matches(binding, receipt, binding["tier"])
            and marker.read_text(encoding="utf-8").strip() == rid,
            "insufficient dispatch is not a verified spent receipt")
    return marker_name

def receipt_check(e, task, tier, root):
    require(nonempty(e.get("question")), "consultation question required")
    r = e["receipt"]
    require(isinstance(r, dict) and set(r) == {"response", "marker", "advice", "verified", "observation"},
            "invalid receipt references")
    response = checked_file(r["response"])
    marker = checked_file(r["marker"])
    advice = checked_file(r["advice"])
    require(root is not None and all(p.resolve().is_relative_to(Path(root).resolve())
                                    for p in (response, marker, advice)),
            "receipt evidence must belong to the task directory")
    require(marker.resolve().parent == Path(root).resolve(), "marker must be beside scratch")
    require(re.fullmatch(r"consultation\.(0[1-9]|1[0-9]|20)\.once", marker.name),
            "numbered consultation marker required")
    binding_path = response.with_suffix(".binding.json")
    request_path = response.with_suffix(".request.json")
    require(binding_path.is_file() and request_path.is_file(), "missing dispatch binding or request")
    binding = json.loads(binding_path.read_text(encoding="utf-8"))
    request = json.loads(request_path.read_bytes())
    require(binding.get("task_id") == task and binding.get("event_sha256") == event_hash(e)
            and binding.get("response_sha256") == r["response"]["sha256"]
            and binding.get("request_sha256") == digest(request_path)
            and binding.get("marker") == marker.name and binding.get("tier") == tier
            and e["problem"] in " ".join([request.get("goal", ""), *request.get("evidence", [])]),
            "dispatch request does not match checkpoint")
    data = json.loads(response.read_text(encoding="utf-8"))
    receipt = data.get("receipt", {})
    require(receipt == dispatch_log(response), "persisted dispatch receipt mismatch")
    rid = data.get("receipt_id")
    require(data.get("schema_version") == 1 and data.get("status") == "completed"
            and data.get("operation") in ("ask", "decide", "improve", "prompt")
            and data.get("receipt_write_failed") is False and nonempty(rid)
            and receipt.get("receipt_id") == rid and receipt.get("outcome") == "completed"
            and receipt.get("operation") == data.get("operation")
            and receipt.get("synthetic") is False
            and type(receipt.get("dispatch_count")) is int and receipt["dispatch_count"] == 1
            and model_matches(binding, receipt, tier),
            "receipt is not a completed matching live consultation")
    require(binding.get("receipt_id") == rid and marker.read_text(encoding="utf-8").strip() == rid,
            "marker receipt mismatch")
    contribution = data.get("contribution")
    expected = {"ask": ("insight", "text"), "decide": ("selection", "option_id"),
                "improve": ("correction", "text"), "prompt": ("brief", "text")}
    kind, field = expected[data["operation"]]
    require(isinstance(contribution, dict) and contribution.get("type") == kind
            and nonempty(contribution.get(field)), "missing usable advice")
    if tier == "strong":
        guidance(contribution[field], e, r.get("observation"))
    proof = json.loads(advice.read_text(encoding="utf-8"))
    require(task is not None and proof.get("task_id") == task and proof.get("checkpoint_id") == e["id"]
            and proof.get("problem") == e["problem"] and proof.get("receipt_id") == rid
            and proof.get("event_sha256") == event_hash(e)
            and proof.get("response_sha256") == r["response"]["sha256"]
            and proof.get("verified") is True and r["verified"] is True
            and nonempty(r["observation"]) and proof.get("observation") == r["observation"],
            "advice verification missing or mismatched")
    return rid, str(marker.resolve())

def same_decision(previous, event):
    return all(previous.get(k) == event.get(k)
               for k in ("kind", "problem", "choice", "question", "evidence"))


def guidance(text, event, observation=None):
    """Parse data only. Never execute a suggested probe."""
    advice = json.loads(text)
    require(isinstance(advice, dict) and set(advice) == {"problem", "action", "invariant", "probe", "expected"}
            and all(nonempty(v) and len(v) <= 500 for v in advice.values())
            and advice["problem"] == event["problem"] and advice["action"] == event["choice"],
            "Invalid or out-of-scope guidance. Reassess the decision.")
    if observation is not None:
        require(observation == advice["expected"], "Contrary observation. Reassess with fresh evidence.")
    return advice


def evaluate(event, *, task_id=None, prior=None, root=None):
    """Classify a checkpoint. Prior is the latest recorded event for each ID."""
    e = event
    check_event(e)
    prior = prior or {}
    same = [row["event"] for row in prior.values()
            if row["event"]["problem"] == e["problem"] and row["event"]["kind"] == "recovery"]
    failures = max([e.get("failures", 0)] + [x.get("failures", 0) for x in same])
    minutes = max([e.get("minutes", 0)] + [x.get("minutes", 0) for x in same])
    attempts = {}
    for x in [*same, e]:
        if x.get("failures", 0) and nonempty(x.get("attempt")):
            attempts.setdefault(x["attempt"], x["failures"])
    if attempts:
        failures = max(failures, next(iter(attempts.values())) + len(attempts) - 1)
    consequential = e.get("consequential", False) or any(x.get("consequential") for x in same)
    kind = e["kind"]
    mandatory = e.get("explicit", False) or e["material"] or (kind == "recovery" and consequential)
    tier = "routine"
    trigger = kind == "recovery" and (failures >= 2 or minutes >= 15 or any(
        x.get(k, False) for x in [*same, e] for k in ("related", "negligible", "sol_failed")))

    def result(status, reason, selected=None):
        return {"status": status, "tier": selected, "reason": reason}
    if nonempty(e.get("user_choice")) and not e.get("explicit", False):
        require(e["user_choice"] == e["choice"], "explicit user choice must be followed")
        return result("LOCAL_RESOLVED", "explicit user choice")
    if mandatory:
        trigger = True
        tier = "strong"
    if not trigger:
        require(nonempty(e.get("reason")), "NOT_APPLICABLE needs a reason")
        return result("NOT_APPLICABLE", e["reason"])
    if not mandatory and nonempty(e.get("local_check")) and nonempty(e.get("local_result")):
        evidence_check(e)
        require(bool(e.get("evidence")), "local resolution needs hashed evidence")
        return result("LOCAL_RESOLVED", e["local_result"])
    if e.get("receipt") is not None:
        receipt_check(e, task_id, tier, root)
        return result("CONSULTED", "matched live receipt and verified advice", tier)
    old = prior.get(e["id"])
    if old and old["decision"]["status"] == "CONSULTED" and event_hash(old["event"]) == event_hash(e):
        receipt_check(old["event"], task_id, tier, root)
        return old["decision"]
    if any(row["decision"]["status"] == "CONSULTED"
           and row["decision"]["tier"] == tier and same_decision(row["event"], e) for row in prior.values()):
        return result("BLOCKED", "prior consultation covers unchanged evidence; use verified advice", tier)
    if nonempty(e.get("unlock")):
        return result("BLOCKED", e["unlock"], tier)
    return result("CONSULT_REQUIRED", "material decision requires " + tier, tier)


def ledger_path(scratch):
    return Path(scratch).resolve().with_name(FILE)


def marker(task):
    require(isinstance(task, str) and TASK.fullmatch(task), "invalid task id")
    return "<!-- amp-checkpoints: " + task + " -->"


@contextmanager
def locked(path):
    lock = path.with_suffix(".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError("checkpoint writer active or stale lock: " + str(lock)) from exc
    try:
        os.close(fd)
        yield
    finally:
        lock.unlink()


def append(path, row):
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=True, sort_keys=True, allow_nan=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def initialize(scratch_path, task_id):
    tag = marker(task_id)
    scratch = Path(scratch_path).resolve()
    require(scratch.is_file(), "SCRATCH.md must exist")
    path = ledger_path(scratch)
    with locked(path):
        text = scratch.read_text(encoding="utf-8")
        tags = re.findall(r"<!-- amp-checkpoints: ([a-z0-9_-]+) -->", text)
        require(not tags or tags == [task_id], "scratch task marker mismatch")
        if path.exists():
            read_history(scratch, task_id)
        else:
            require(not tags, "missing checkpoint history")
            append(path, {"version": 1, "task_id": task_id})
            with scratch.open("a", encoding="utf-8") as f:
                f.write("\n" + tag + "\n")
    return path


def participates(scratch):
    """Legacy notes remain opt-in. Any marker or ledger requires validation."""
    scratch = Path(scratch)
    return ledger_path(scratch).exists() or (scratch.is_file() and
            "<!-- amp-checkpoints:" in scratch.read_text(encoding="utf-8"))



def transition(old, new):
    if not old:
        return
    require((old["kind"], old["problem"]) == (new["kind"], new["problem"]), "checkpoint identity changed")
    require(old.get("attempt") == new.get("attempt"), "checkpoint attempt changed")
    for field in ("failures", "minutes"):
        require(new.get(field, 0) >= old.get(field, 0), "checkpoint counter decreased: " + field)
    for field in ("material", "delegated", "explicit", "related", "negligible", "sol_failed", "consequential"):
        require(not old.get(field) or new.get(field), "checkpoint trigger removed: " + field)


def read_history(scratch, task):
    path = ledger_path(scratch)
    text = Path(scratch).read_text(encoding="utf-8")
    tags = re.findall(r"<!-- amp-checkpoints: ([a-z0-9_-]+) -->", text)
    require(tags == [task], "missing or mismatched task marker")
    with path.open(encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    require(rows and rows[0] == {"version": 1, "task_id": task}, "invalid checkpoint header")
    latest, receipts = {}, {}
    for row in rows[1:]:
        require(isinstance(row, dict) and set(row) == {"event", "decision"}, "invalid history row")
        e = row["event"]
        check_event(e)
        old = latest.get(e["id"])
        transition(old["event"] if old else None, e)
        if e.get("receipt"):
            refs = e["receipt"]
            for key in ("marker:" + os.path.normcase(str(Path(refs["marker"]["path"]).resolve())),
                        "response:" + refs["response"]["sha256"]):
                require(key not in receipts or receipts[key] == e["id"], "receipt reused")
                receipts[key] = e["id"]
        latest[e["id"]] = row
    return latest, receipts, len(rows) - 1


def evaluate_task(scratch_path, task_id, event):
    latest = read_history(scratch_path, task_id)[0]
    evidence_check(event)
    return evaluate(event, task_id=task_id, prior=latest, root=Path(scratch_path).resolve().parent)


def record(scratch_path, task_id, event, decision=None):
    path = ledger_path(scratch_path)
    with locked(path):
        latest, receipts, _ = read_history(scratch_path, task_id)
        check_event(event)
        old = latest.get(event["id"])
        transition(old["event"] if old else None, event)
        evidence_check(event)
        computed = evaluate(event, task_id=task_id, prior=latest, root=path.parent)
        require(decision is None or decision == computed, "decision does not match evaluator")
        if computed["status"] == "CONSULTED" and not event.get("receipt"):
            return computed  # Keep the original proof on an unchanged replay.
        if event.get("receipt"):
            refs = event["receipt"]
            for key in ("marker:" + os.path.normcase(str(Path(refs["marker"]["path"]).resolve())),
                        "response:" + refs["response"]["sha256"]):
                require(key not in receipts or receipts[key] == event["id"], "receipt reused")
        if old != {"event": event, "decision": computed}:
            append(path, {"event": event, "decision": computed})
        return computed

def audit(scratch_path, task_id):
    errors, missing, decisions = [], [], []
    count = 0
    try:
        latest, _, count = read_history(scratch_path, task_id)
        contexts = {}
        history = []
        prefix = {}
        with ledger_path(scratch_path).open(encoding="utf-8") as f:
            next(f)
            for line in f:
                historical = json.loads(line)
                history.append(historical)
                eid = historical["event"]["id"]
                contexts[eid] = dict(prefix)
                prefix[eid] = historical
        for row in latest.values():
            e = row["event"]
            try:
                evidence_check(e)
                d = evaluate(e, task_id=task_id, prior=contexts[e["id"]], root=ledger_path(scratch_path).parent)
                require(d == row["decision"], "decision stale or unsupported")
                decisions.append({"id": e["id"], "kind": e["kind"], **d})
                if d["status"] in ("CONSULT_REQUIRED", "BLOCKED"):
                    errors.append(e["id"] + ": " + d["status"])
            except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
                errors.append(e["id"] + ": " + str(exc))
        _, used, _ = read_history(scratch_path, task_id)
        root = ledger_path(scratch_path).parent
        for path in root.glob("consultation*.once"):
            key = "marker:" + os.path.normcase(str(path.resolve()))
            if key in used:
                continue
            matched = False
            for binding in root.glob("*.response.binding.json"):
                try:
                    if retained_insufficient(binding, task_id, history, root) == path.name:
                        matched = True
                        break
                except (ValueError, OSError, KeyError, TypeError, AttributeError):
                    continue
            if not matched:
                errors.append("unreconciled consultation marker: " + str(path))
        present = {r["event"]["kind"] for r in latest.values()}
        missing = [kind for kind in KINDS if kind not in present]
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        errors.append(str(exc))
        missing = list(KINDS)
    metrics = {"events": count, "checkpoints": len(decisions),
               "statuses": {s: sum(d["status"] == s for d in decisions)
                            for s in ("LOCAL_RESOLVED", "NOT_APPLICABLE", "CONSULT_REQUIRED", "CONSULTED", "BLOCKED")}}
    return {"ok": not errors, "errors": errors, "missing": missing,
            "decisions": decisions, "metrics": metrics}


def summary(scratch_path, task_id):
    return audit(scratch_path, task_id)["metrics"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("init", "evaluate", "record", "audit", "summary"))
    p.add_argument("--scratch", required=True)
    p.add_argument("--task", required=True)
    p.add_argument("--event", help="JSON file, or - for stdin")
    a = p.parse_args()
    try:
        if a.command == "init":
            out = {"ledger": str(initialize(a.scratch, a.task))}
        elif a.command in ("evaluate", "record"):
            require(a.event, "--event required")
            raw = sys.stdin.read() if a.event == "-" else Path(a.event).read_text(encoding="utf-8")
            e = json.loads(raw)
            out = record(a.scratch, a.task, e) if a.command == "record" else evaluate_task(a.scratch, a.task, e)
        elif a.command == "audit":
            out = audit(a.scratch, a.task)
        else:
            out = summary(a.scratch, a.task)
        if a.command in ("record", "evaluate"):
            out["checkpoint"] = event_hash(e)
        print(json.dumps(out))
        return 1 if a.command == "audit" and (not out["ok"] or out["missing"]) else 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
