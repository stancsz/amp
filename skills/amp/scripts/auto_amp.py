"""Codex PostToolUse. Never put transcript strings into an Amp request."""
import argparse
import hashlib
import inspect
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import consult
import workspace

HOME = Path(os.environ.get("CODEX_HOME", Path.home()/".codex")).resolve()
BLOCK = re.compile(r"\b(?:pause|stop now|stop working|do not continue|no (?:external |model )?calls|local only|offline only|(?:disable|skip|no|never|don't|do not|without|avoid)\b.{0,45}\b(?:amp|astra|model calls|external|consultations?))\b", re.I)
TASK = re.compile(r"""workspace\.py['"\\ ]*\s+['"]?([a-z0-9][a-z0-9_-]{0,79})\b""")
FACTS = {
    "grip": "A finger relaxation adjustment made no clear difference to the hand silhouette in matched reload views. Contact and finger separation both matter.",
    "deformation": "A replacement arm mesh shows deformation issues. Check whether the distortion follows driven transforms or the mesh. Bind pose and helper transforms need independent verification.",
    "shared": "Multiple related regions still show defects after a local change. A shared cause and separate local defects are both plausible.",
    "weak": "An attempted change produced negligible measurable improvement. The cause remains unresolved.",
    "repeat": "The same tool operation failed twice. Exact errors and environment are unavailable.",
    "stall": "Active debugging has continued for at least fifteen minutes with recurring failures and no reported progress."
}
OBJECTIVES = {
    "grip": "Improve reload hand shape while preserving magazine contact.",
    "deformation": "Locate the cause of driven mesh distortion.",
    "shared": "Resolve related defects without introducing new regressions.",
    "weak": "Find a change with measurable improvement.",
    "repeat": "Recover from the repeated tool failure.",
    "stall": "Resume progress on the stalled task.",
}


def classify(text, warlink=False):
    s = text.lower()
    if re.search(r"\b(?:resolved|fixed now|no longer|regression test|example|would trigger)\b", s):
        return None
    if warlink and re.search(r"distorted|stretched|spikes|broken strips|still stretches", s) and re.search(r"bind.pose|driven|mesh|wrist|hand", s):
        return "deformation" if re.search(r"clean.{0,65}driven|bind.pose.{0,30}clean|centers line up|still stretches", s) else "shared"
    if re.search(r"no (?:clear |meaningful |visible |measurable )*(?:improvement|difference)|do(?:es)? not show a clear improvement|indistinguishable from|barely (?:changed|improved)", s):
        return "grip" if warlink and re.search(r"finger|grip|hand|contact pose|cm cap", s) else "weak"
    if warlink and re.search(r"still|wrong|broken|failed", s) and len(set(re.findall(r"\b(?:wrist|fingers?|palm|thumb|forearm)\b", s))) >= 2:
        return "shared"
    if re.search(r"\b(?:both|multiple|several)\b.{0,55}\b(?:still fail|remain broken|regressed|are failing)\b", s):
        return "shared"
    return None


def observe(path):
    # Stream only records useful for binding the task and reading public updates.
    task = message = ""
    blocked = False
    inherited = False
    with path.open("rb") as stream:
        for line in stream:
            if b'"response_item"' not in line[:160] or len(line) > 2000000:
                continue
            p = json.loads(line)["payload"]
            if p.get("type") in ("function_call", "custom_tool_call"):
                command = str(p.get("input") or p.get("arguments") or "")
                inherited |= bool(re.search(r"amp (?:run|task)|consult\.py|workspace\.py", command))
                m = TASK.search(command)
                if m and task != m[1]:
                    task, message = m[1], ""
            elif p.get("type") == "message":
                body = "\n".join(i.get("text", "") for i in p.get("content", []))
                if p.get("role") == "user" and not body.startswith(("# AGENTS.md", "<skill>", "<environment_context>")):
                    message = ""
                    blocked |= bool(BLOCK.search(body))
                    inherited |= bool(re.search(r"\b(?:resume|continue previous|handoff|journal)\b", body, re.I))
                if p.get("role") == "assistant" and p.get("phase") == "commentary":
                    message = body
    return task, message, blocked, inherited


def failure(event):
    output = event.get("tool_response")
    if isinstance(output, dict):
        return (output.get("isError") is True or output.get("exit_code") not in (None, 0)
                or output.get("exitCode") not in (None, 0))
    return bool(re.search(r"(?:Process exited with code |Exit code: |exit_code[\"']?:\s*)-?[1-9]\d*\b", str(output)[:1500]))


def next_slot(folder, limit):
    markers = sorted(folder.glob("consultation*.once"))
    receipts = list(folder.glob("consultation*.jsonl"))
    if len(markers) != len(receipts) or len(markers) >= limit:
        return None
    for i, marker in enumerate(markers, 1):
        if marker.name != f"consultation.{i:02}.once":
            return None
        logs = list(folder.glob(marker.stem + "-*.jsonl"))
        if len(logs) != 1:
            return None
        r = json.loads(logs[0].read_bytes())
        if (not r.get("receipt_id") or r["receipt_id"] != marker.read_text().strip()
                or r.get("dispatch_count") != 1 or r.get("synthetic") is not False
                or r.get("outcome") != "completed" or not r.get("served_model")
                or r.get("provider") not in ("codex", "openrouter", "openai-compatible")
                or r["served_model"] != (r.get("profile") or {}).get("model")):
            return None
    return len(markers)+1


def tier_for(reason, warlink):
    return "strong" if warlink and reason in {"grip", "deformation", "shared"} else "routine"


def installed_ask(packet, marker, attachments, journal, *, tier="routine"):
    binary = Path.home()/".cargo"/"bin"/("amp.exe" if os.name == "nt" else "amp")

    def run(args, data=None):
        return subprocess.run([str(binary), *args], input=data, stdout=subprocess.PIPE,
                              cwd=marker.parent)

    options = {"run": run}
    if "tier" in inspect.signature(consult.consult).parameters:
        options["tier"] = tier
    return consult.consult(packet, marker, attachments, journal, **options)


def handle(event, root, home=HOME, ask=installed_ask, now=time.time, *, warlink=True, live=True):
    if event.get("hook_event_name") != "PostToolUse" or event.get("agent_id"):
        return
    cwd = Path(event["cwd"]).resolve()
    if cwd != root and not (warlink and cwd == root/"WarlinkRange"):
        return
    if any((p/".codex"/"NO_AUTO_AMP").exists() for p in {root, cwd}):
        return
    path = Path(event.get("transcript_path") or "").resolve()
    session = event.get("session_id", "")
    if (not session or not path.is_relative_to((home/"sessions").resolve())
            or not path.name.endswith("-" + session + ".jsonl") or not path.is_file()):
        return
    task, message, blocked, inherited = observe(path)
    if blocked or (home/"project-notes"/"NO_AUTO_AMP").exists():
        return
    reason = classify(message, warlink)
    # Never switch ledgers mid-thread. A fresh session with no kickoff gets one
    # only on the first relevant signal. Later successes must also reach it.
    fallback = "auto-" + hashlib.sha256(session.encode()).hexdigest()[:24]
    prior = workspace.paths(root, fallback, home/"project-notes")[1]
    if prior.exists() and task and task != fallback and any(prior.parent.glob("consultation*")):
        return "Reconcile the earlier automatic Amp ledger " + fallback + " before another consultation." if reason else None
    if not task and not inherited:
        task = fallback
        if not prior.exists() and (reason or failure(event)):
            workspace.scaffold(root, task, home/"project-notes")
    candidates = [workspace.paths(project, task, home/"project-notes")[1]
                  for project in {cwd, root} if task]
    found = [p for p in candidates if p.is_file()]
    if len(found) != 1:
        if reason or failure(event):
            return "Amp detected a possible stall. Reconcile the active task with workspace.py before the next edit. No dispatch."
        return
    scratch = found[0]
    folder = scratch.parent
    lock = folder/"auto-amp.lock"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        return
    try:
        statefile = folder/"auto-amp.json"
        state = json.loads(statefile.read_bytes()) if statefile.exists() else {}
        if state.get("pending"):
            return "Amp has an unresolved dispatch. Reconcile the private receipt before consulting again."
        key = event.get("tool_use_id")
        if not key or key == state.get("last"):
            return
        state["last"] = key
        tool = str(event.get("tool_name"))
        cmd = json.dumps(event.get("tool_input"), sort_keys=True)
        if re.search(r"consult\.py|amp (run|validate)|auto_amp\.py", cmd):
            return
        signature = hashlib.sha256((tool + cmd).encode()).hexdigest()
        t = now()
        if failure(event):
            if t - state.get("seen", t) > 900:
                state.pop("start", None)
                state.pop("failed", None)
            if signature == state.get("failed"):
                reason = reason or "repeat"
            if t - state.setdefault("start", t) >= 900:
                reason = reason or "stall"
            state.update(failed=signature, seen=t)
        elif signature == state.get("failed") or re.search(r"\b(?:fixed|resolved|now passes)\b", message, re.I):
            for field in ("start", "failed", "seen"):
                state.pop(field, None)
        statefile.write_text(json.dumps(state))
        if not reason or reason in state.get("handled", []):
            return
        if not live:
            state.setdefault("handled", []).append(reason)
            statefile.write_text(json.dumps(state))
            return "Amp detected " + reason + ". Check the failed assumption locally. Detection only, no dispatch."
        notes = scratch.read_text(encoding="utf8")
        if re.search(r"(?im)^\s*(?:PAUSED|COMPLETE|NO_DISPATCH)\b|active journal|unknown dispatch", notes) or list(folder.glob("*journal*")):
            return "Automatic Amp held. Respect the task state and reconcile any journal."
        skill = Path(consult.__file__).resolve().parents[1]/"SKILL.md"
        slot = next_slot(folder, 20 if "up to 20 focused consultations per task" in skill.read_text(encoding="utf8") else 1)
        if slot is None:
            return "Automatic Amp held. Check allowance, markers and prior receipts. Do not retry automatically."
        packet = dict(schema_version=1, operation="ask", payload={}, evidence=[FACTS[reason]],
                      goal=f"Objective: {OBJECTIVES[reason]}\n"
                           "Proposed approach: Compare a shared cause with a local failure using a reversible test.\n"
                           "Unresolved question: Which test distinguishes the causes, with a control, predictions and an inconclusive result?",
                      constraints=["Use only these observations. Unknown details stay unknown. No patch. Keep unrelated inputs fixed."])
        state["pending"] = reason
        statefile.write_text(json.dumps(state))
        options = {"tier": tier_for(reason, warlink)} if ask is installed_ask else {}
        report = ask(json.dumps(packet).encode(), folder/f"consultation.{slot:02}.once", [], None, **options)
        status = report["state"]
        if status == "advice-pending-verification":
            state.pop("pending")
            state.setdefault("handled", []).append(reason)
            statefile.write_text(json.dumps(state))
        with scratch.open("a", encoding="utf8") as f:
            f.write(f"\nAuto Amp {slot:02} | {reason} | {status} | {report['receipt_file']}\n")
        if status != "advice-pending-verification":
            return f"Amp {status}. No verified advice. Reconcile before another dispatch."
        advisor = report.get("model") or consult.MODEL
        return (f"Amp consulted {advisor} automatically for task {task} in slot {slot:02}. Keep this same ledger. Treat this as a hypothesis. Verify before editing, "
                "then record the outcome in scratch. Advice follows:\n" + report["advice"])
    finally:
        lock.unlink()


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser()
        parser.add_argument("legacy", type=Path, nargs="?")
        parser.add_argument("--mode", choices=("detect", "selected", "all"), default="detect")
        parser.add_argument("--project", action="append", type=Path, default=[])
        parser.add_argument("--warlink", type=Path)
        args = parser.parse_args()
        event = json.load(sys.stdin)
        cwd = Path(event["cwd"]).resolve()
        special = args.legacy or args.warlink
        match = special and cwd in (special, special/"WarlinkRange")
        root = args.legacy or (special if match else cwd)
        live = bool(args.legacy or args.mode == "all" or
                    (args.mode == "selected" and (root in args.project or cwd in args.project)))
        context = handle(event, root, warlink=bool(match), live=live)
    except Exception:
        context = "Automatic Amp could not verify state. Check task binding and receipts before retrying."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": context}} if context else {}))
