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
import thread_guard
from amp_limits import CONSULTATION_LIMIT
import product_quality
import workspace

HOME = Path(os.environ.get("CODEX_HOME", Path.home()/".codex")).resolve()
BLOCK = re.compile(r"\b(?:pause|stop now|stop working|do not continue|no (?:external |model )?calls|local only|offline only|(?:disable|skip|no|never|don't|do not|without|avoid)\b.{0,45}\b(?:amp|astra|model calls|external|consultations?))\b", re.I)
TASK = re.compile(r"""workspace\.py['"\\ ]*\s+['"]?([a-z0-9][a-z0-9_-]{0,79})\b""")
FACTS = {
    "focus": "A requested foreground action failed repeatedly. Check one safe, read-only signal that distinguishes stale identity from unavailable focus. Do not send input or bypass policy.",
    "shared": "Multiple related regions still show defects after a local change. A shared cause and separate local defects are both plausible.",
    "weak": "The observations conflict or do not establish a measured change or acceptance result; direction and cause are unknown.",
    "repeat": "The same tool operation failed twice. Exact errors and environment are unavailable.",
    "stall": "Active debugging has continued for at least fifteen minutes with recurring failures and no reported progress."
}


RESUMABLE_FAILURES = frozenset({"weak", "shared"})
CHILD_SCOPE_MAX_SECONDS = 900
CHILD_RECOVERY_GUIDANCE = (
    "Use one independent safe alternative explicitly authorized within this exact task scope. "
    "Do not repeat the failing action, expand scope, or incur automatic spending. "
    "If no authorized alternative remains or permission is unclear, stop and ask your parent."
)
CHILD_RECOVERY_ESCALATION = (
    "The recovery attempt failed after two distinct confirmed tool failures since the recovery guidance. "
    "Parent decision requested on whether and how to proceed."
)
CHILD_ESCALATION_GUIDANCE = {
    "ambiguity": "Ask your parent to clarify the ambiguous task or result before proceeding. Stay within existing authorization.",
    "permission": "Ask your parent to confirm whether another recovery action is permitted. Do not proceed until permission is explicit.",
    "exhausted": "Ask your parent for the next permitted step or to stop; the authorized alternatives are exhausted.",
}


def classify(text):
    s = re.sub(r"\b(?:removed|eliminated|corrected) (?:the )?stretched silhouette\b", "", text.lower())
    if re.search(r"\b(?:resolved|fixed now|no longer|regression test|example|would trigger)\b", s):
        return None
    measured_change = re.search(r"\b(?:measured|quantified|recorded)\b.{0,80}\b(?:changed|change|difference|delta|shift)\b", s)
    observed_miss = re.search(
        r"\b(?:outcome|result|acceptance|target)\b.{0,80}\b(?:still fails?|remains? (?:below|unmet|unchanged|inadequate|fragmented|unacceptable)|(?:did|does) not meet)\b", s)
    completed_nonpass = re.search(r"\bneither (?:candidate|option|variant) passed\b", s)
    pending_or_future = re.search(r"\b(?:will|pending|unverified|untested|unknown)\b", s)
    if measured_change and re.search(r"\bbut\b", s) and (observed_miss or completed_nonpass) and not pending_or_future:
        return "weak"
    if observed_miss and not pending_or_future:
        return "weak"
    if re.search(r"\b(?:made|left)\b.{0,60}\bworse\b|\bworsened\b", s):
        return "weak"
    if re.search(r"\bmatching\b.{0,80}\balone\b.{0,45}\b(?:does|do) not fix\b", s):
        return "weak"
    if re.search(r"\b(?:aligned|changed|moved|shifted)\b.{0,100}\b(?:yet|but|while)\b.{0,80}\b(?:stayed|remained|still)\b.{0,80}\b(?:stretched|fragmented|distorted|broken)\b", s):
        return "weak"
    if re.search(r"\b(?:clean|passes|correct)\b.{0,80}\bwhile\b.{0,120}\b(?:driven|changed|modified|candidate)\b.{0,60}\b(?:distorted|truncated|fails|broken|incorrect)\b", s):
        return "weak"
    if re.search(r"no (?:clear |meaningful |visible |measurable )*(?:[a-z][\w-]* )?(?:improvement|difference)|do(?:es)? not show a clear improvement|indistinguishable from|barely (?:changed|improved)", s):
        return "weak"
    if re.search(r"\b(?:both|multiple|several)\b.{0,55}\b(?:still fail|remain broken|regressed|are failing)\b", s):
        return "shared"
    return None


def weak_packet(message):
    """Return fixed, bounded packet text without forwarding transcript text."""
    s = message.lower()
    pending = re.search(r"\b(?:will|pending|unverified|untested)\b", s)
    negated = re.search(
        r"\b(?:not|never|no longer|didn't|doesn't|isn't|wasn't)\b.{0,35}"
        r"\b(?:worse|worsened|worsening|changed|change|difference|below|unmet|fail(?:s|ed)?)\b",
        s,
    )
    if pending or negated:
        return (
            FACTS["weak"],
            "What smallest reversible check would clarify the conflicting or incomplete result against a working control? "
            "State predictions and an inconclusive result.",
        )

    no_measurement = re.search(
        r"\b(?:no|zero|nil|none)\s+(?:(?:measured|measurable|quantified|recorded)\s+)?"
        r"(?:output\s+)?(?:change|difference|delta|shift)\b|"
        r"\b(?:measured|quantified|recorded)\s+(?:no|zero|nil|none)\s+"
        r"(?:output\s+)?(?:change|difference|delta|shift)\b|"
        r"\b(?:measured|quantified|recorded)\s+(?:output\s+)?"
        r"(?:change|difference|delta|shift)\s+(?:was|is)\s+(?:zero|nil|none)\b|"
        r"\bno\b.{0,25}\b(?:change|difference|delta|shift)\b.{0,25}\b(?:measured|recorded|observed)\b",
        s,
    )
    worsening = re.search(r"\b(?:made|left)\b.{0,60}\bworse\b|\bworsened\b", s)
    positive_outcome = re.search(
        r"\b(?:outcome|result|acceptance|target|output|check)\b.{0,80}"
        r"\b(?:now|currently|verified|confirmed|correct|met|fixed|resolved|acceptable)\b",
        s,
    )
    measured_change = re.search(
        r"\b(?:measured|quantified|recorded)\b.{0,80}\b(?:changed|change|difference|delta|shift)\b", s
    )
    observed_miss = re.search(
        r"\b(?:outcome|result|acceptance|target)\b.{0,80}"
        r"\b(?:still fails?|remains? (?:below|unmet|unchanged|inadequate|fragmented|unacceptable)|"
        r"(?:did|does) not meet)\b",
        s,
    )
    if no_measurement or (positive_outcome and (worsening or observed_miss)):
        return (
            FACTS["weak"],
            "What smallest reversible check would clarify the conflicting or incomplete result against a working control? "
            "State predictions and an inconclusive result.",
        )

    if worsening:
        return (
            "The reported outcome worsened after the attempt; cause unknown.",
            "What smallest reversible check would confirm whether the reported worsening is repeatable "
            "against a healthy control? State predicted outcomes and one inconclusive result.",
        )

    if measured_change and observed_miss and re.search(r"\bbut\b", s):
        return (
            "The measured output changed, but acceptance remains unmet; direction and cause unknown.",
            "What smallest reversible comparison would show whether the reported measurement change "
            "moves the target toward acceptance? State the control, predictions and one inconclusive result.",
        )

    return (
        FACTS["weak"],
        "What smallest reversible check would clarify the conflicting or incomplete result against a working control? "
        "State predictions and an inconclusive result.",
    )



def focus_signal(messages):
    count = 0
    for msg in messages[-8:]:
        s = msg.lower()
        if re.search(r"focus (?:verified|restored)|(?:successfully |now )focused|has focus|foreground verified", s):
            count = 0
        elif re.search(r"\b(?:focus|activate|foreground|activation)\b", s) and re.search(r"failed|blocked|deni(?:ed|es|al)|couldn.t|cannot|still unable|refused|didn.t (?:activate|focus)", s):
            count += 1
        else:
            continue
    if messages and re.search(r"idle gate|desktop (?:is |was )?(?:still )?(?:active|busy)|wait for idle|waiting for (?:user|you)", messages[-1], re.I):
        return None
    return "focus" if count >= 2 else None


def trace(folder, event, outcome, **fields):
    # An opt-in trial stores event identifiers and executable fingerprints only.
    if folder is None:
        return
    folder.mkdir(parents=True, exist_ok=True)
    record = {k: event.get(k) for k in ("session_id", "turn_id", "tool_use_id")}
    for name, path in (("script", __file__), ("helper", consult.__file__)):
        record[name] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    record.update(at=time.time(), outcome=outcome, **fields)
    with (folder/"events.jsonl").open("a", encoding="utf8") as f:
        f.write(json.dumps(record)+"\n")


def reserve(folder, session):
    # Four nonrefundable $1.25 reservations. A failed or interrupted run consumes one.
    # At $1/M prompt, $4/M generated, 1,048,576 + 6144 tokens cost <= $1.074.
    for index in range(4):
        ticket = folder/f"reservation-{index}.json"
        try:
            with ticket.open("x", encoding="utf8") as f:
                json.dump(dict(session=session, at=time.time(), cents=125), f)
            return ticket
        except FileExistsError:
            continue
    return None


def trial_env():
    return dict(os.environ, AMP_ROUTINE_PROVIDER="openrouter", AMP_ROUTINE_MODEL="minimax/minimax-m4",
                AMP_ROUTINE_EFFORT="medium", AMP_ROUTINE_BASE_URL="", AMP_BOUNDED_M4="1",
                AMP_ROUTINE_API_KEY="${OPENROUTER_API_KEY}")


def trial_for(event):
    folder = HOME/"amp-luna-trial"
    config = folder/"scope.json"
    if config.is_file():
        spec = json.loads(config.read_bytes())
        session = event.get("session_id")
        if session in spec["sessions"] and time.time() < spec["until"]:
            # Shell commands may run in a different directory than file edits.
            approved = [spec["sessions"][session], *spec.get("additional_cwds", {}).get(session, [])]
            if Path(event["cwd"]).resolve() in {Path(d).resolve() for d in approved}:
                return folder
    return None


def observe_only_requested(folder):
    if folder is None:
        return False
    try:
        spec = json.loads((folder/"scope.json").read_bytes())
    except (OSError, TypeError, ValueError):
        return False
    return isinstance(spec, dict) and spec.get("observe_only") is True


def observe_only_scope(folder, event, now=time.time):
    """Recognize an exact, active, explicitly passive trial scope."""
    if folder is None:
        return False
    try:
        spec = json.loads((folder/"scope.json").read_bytes())
        if not isinstance(spec, dict) or not isinstance(spec.get("sessions"), dict):
            return False
        session = event.get("session_id")
        cwd = canonical_cwd(event.get("cwd"))
        expiry = spec.get("until")
        additional = spec.get("additional_cwds", {})
        if not isinstance(additional, dict):
            return False
        extra_paths = additional.get(session, [])
        if not isinstance(extra_paths, list):
            return False
        approved = [spec["sessions"][session], *extra_paths]
        paths = [canonical_cwd(value) for value in approved]
        current = now()
    except (KeyError, OSError, TypeError, ValueError):
        return False
    return (isinstance(spec, dict) and spec.get("observe_only") is True
            and isinstance(session, str) and bool(session.strip()) and cwd is not None
            and all(path is not None for path in paths) and cwd in paths
            and isinstance(expiry, (int, float)) and not isinstance(expiry, bool)
            and current < expiry <= current + 900)



WAITING = re.compile(
    r"\b(?:once you|if you|when you|after you|please (?:bring|upload|provide|send|confirm|approve)|"
    r"waiting for|awaiting|need (?:your|you)|missing (?:input|capture)|pending handoff|blocked on)\b", re.I)
PROMISE = re.compile(r"\bI(?: will|['\u2019]ll) (?:measure|test|verify|check|compare|run|trace|inspect)\b", re.I)


TEST_HOLD = re.compile(
    r"\b(?:(?:do not|don['\u2019]t|never) (?:run|start|perform|execute) (?:any |more |another |the |next )*tests?"
    r"|(?:ask|wait) for (?:my )?(?:approval|permission) before (?:testing|running tests))\b", re.I)
TEST_RELEASE = re.compile(r"^\s*I approve running the next test[.!]?\s*$", re.I)
PREFINISH_FINALIZATION = re.compile(
    r"\b(?:hand(?:ing)? (?:this |the work )?off|handoff|wrap(?:ping)? up|"
    r"finali[sz](?:e|ing)|close(?:ing)? out (?:the |this )?task|ready to finish|"
    r"(?:i am|i'm|we are|we're) (?:done|finished)(?: for now| here)?)\b", re.I)
PREFINISH_VERIFIED = re.compile(
    r"\b(?:the (?:issue|defect|problem|outcome) (?:is|was) (?:resolved|fixed)|"
    r"(?:tests?|checks?|control) passed|(?:fix|result|recovery) (?:is |was )?verified|"
    r"no longer (?:fails|shows|looks))\b", re.I)
PREFINISH_UNRESOLVED = re.compile(
    r"\b(?:unresolved|not resolved|still (?:fails|worse|stretched|distorted|broken)|(?:made|left)\b.{0,40}\bworse|"
    r"failure remains|issue persists|(?:outcome|result|acceptance) remains below)\b", re.I)
PREFINISH_REMINDER = (
    "Before handoff, check whether one authorized discriminating test remains for this unresolved failure. "
    "If so, run at most one within the existing scope and report its result. Otherwise state why it cannot run. "
    "Respect stops, approvals, missing input, and task boundaries. No provider calls or scope expansion."
)


def observe(path, updates=None, resumed=None, correction=None, prefinish=None, completion=None):
    passed = False
    unresolved = False
    prefinish_failure = None
    # Stream only records useful for binding the task and reading public updates.
    task = message = ""
    blocked = False
    test_hold = False
    inherited = False
    completion_matches = []
    completion_needles = (tuple(completion.get(k).encode() for k in ("session_id", "turn_id", "tool_use_id"))
                          if completion is not None and all(isinstance(completion.get(k), str) and completion[k]
                                                            for k in ("session_id", "turn_id", "tool_use_id"))
                          else ())
    with path.open("rb", buffering=1024 * 1024) as stream:
        for line in stream:
            is_response_item = b'"response_item"' in line[:160]
            is_completion = bool(completion_needles) and b'"item_completed"' in line[:256] \
                and all(needle in line for needle in completion_needles)
            if not is_response_item and not is_completion:
                continue
            if len(line) > 2000000:
                if (is_completion and all(isinstance(completion.get(k), str) and completion[k].encode() in line
                                          for k in ("session_id", "turn_id", "tool_use_id"))):
                    completion_matches.append(None)
                continue
            try:
                record = json.loads(line)
            except (ValueError, TypeError):
                if (is_completion and all(isinstance(completion.get(k), str) and completion[k].encode() in line
                                          for k in ("session_id", "turn_id", "tool_use_id"))):
                    completion_matches.append(None)
                continue
            if is_completion:
                envelope = record.get("payload") if isinstance(record, dict) else None
                item = envelope.get("item") if isinstance(envelope, dict) else None
                if (record.get("type") in ("event_msg", "response_item")
                        and isinstance(envelope, dict) and envelope.get("type") == "item_completed"
                        and envelope.get("thread_id") == completion.get("session_id")
                        and envelope.get("turn_id") == completion.get("turn_id")
                        and isinstance(item, dict) and item.get("type") == "CommandExecution"
                        and item.get("id") == completion.get("tool_use_id")):
                    code, status = item.get("exit_code"), item.get("status")
                    if not isinstance(code, int) or isinstance(code, bool):
                        completion_matches.append(None)
                    elif (status, code) == ("completed", 0):
                        completion_matches.append(False)
                    elif status == "failed" and code != 0:
                        completion_matches.append(True)
                    else:
                        completion_matches.append(None)
            if not is_response_item:
                continue
            p = record["payload"]
            # The app delivers cross-thread prompts as a structured tool result.
            if (p.get("type") == "function_call_output" and p.get("namespace") == "codex_app"
                    and p.get("name") == "send_message_to_thread"):
                output = p.get("output")
                if isinstance(output, str) and output.startswith("<codex_delegation>"):
                    match = re.search(r"<input>(.*?)</input>", output, re.S)
                    if match:
                        p = dict(type="message", role="user", delegated=True, content=[dict(text=match[1].strip())])
            if p.get("type") in ("function_call", "custom_tool_call"):
                command = str(p.get("input") or p.get("arguments") or "")
                inherited |= bool(re.search(r"amp (?:run|task)|consult\.py|workspace\.py", command))
                m = TASK.search(command)
                if m and task != m[1]:
                    task, message = m[1], ""
                    unresolved = False
                    prefinish_failure = None
                    passed = False
                    for signals in (updates, resumed, correction):
                        if signals is not None:
                            signals.clear()
            elif p.get("type") == "message":
                body = "\n".join(i.get("text", "") for i in p.get("content", []))
                if p.get("role") == "user" and not body.startswith(("# AGENTS.md", "<skill>", "<environment_context>")):
                    message = ""
                    if not re.match(r"^(?:continue|resume)\b", body, re.I):
                        prefinish_failure = None
                    if correction is not None:
                        correction.clear()
                        if passed and re.search(r"\bstill accepts?\b.{0,45}\b(?:wrong|invalid|incorrect)\b.{0,45}\bas (?:correct|valid)\b", body, re.I):
                            correction.append(True)
                    passed = False
                    if resumed is not None:
                        resumed.clear()
                        if unresolved and promised and re.fullmatch(r"(?:continue|resume)[.! ]*", body, re.I):
                            resumed.append("local-" + promised)
                        elif unresolved and re.match(r"^(continue|resume)\b", body, re.I):
                            resumed.append(unresolved)
                    unresolved = False
                    intent = re.sub(r"\bwithout (?:remembering to invoke Amp|a manual consultation)\b", "automatically", body, flags=re.I)
                    blocked |= bool(BLOCK.search(intent))
                    if TEST_HOLD.search(body):
                        test_hold = True
                    elif not p.get("delegated") and TEST_RELEASE.fullmatch(body):
                        test_hold = False
                    inherited |= bool(re.search(r"\b(?:resume|continue previous|handoff|journal)\b", body, re.I))
                if p.get("role") == "assistant" and p.get("phase") in ("commentary", "final_answer"):
                    current_failure = classify(body) if task and not WAITING.search(body) else None
                    if PREFINISH_VERIFIED.search(body) or WAITING.search(body):
                        prefinish_failure = None
                    elif current_failure in RESUMABLE_FAILURES or PREFINISH_UNRESOLVED.search(body):
                        prefinish_failure = True
                    if (prefinish is not None and prefinish_failure
                            and PREFINISH_FINALIZATION.search(body)
                            and not PREFINISH_VERIFIED.search(body) and not WAITING.search(body)):
                        prefinish.append(True)
                if p.get("role") == "assistant" and p.get("phase") == "final_answer":
                    if resumed is not None:
                        resumed.clear()
                    if correction is not None:
                        correction.clear()
                        passed = bool(task and re.search(r"\b(?:fixtures|tests|checks) pass(?:ed)?\b", body, re.I))
                    unresolved = classify(body) if task and not WAITING.search(body) else None
                    if unresolved not in RESUMABLE_FAILURES:
                        unresolved = None
                    promised = hashlib.sha256(line).hexdigest() if PROMISE.search(body) else ""
                if p.get("role") == "assistant" and p.get("phase") == "commentary":
                    if resumed and (WAITING.search(body) or re.search(r"\b(resolved|fixed now|no longer|now passes|recovered)\b", body, re.I)):
                        resumed.clear()
                    if correction and (WAITING.search(body) or re.search(
                            r"\b(?:probe|retest|counterexample|reproduce|resolved|now rejects|negative case)\b", body, re.I)):
                        correction.clear()
                    message = body
                    if updates is not None:
                        updates.append(body)
    if completion is not None:
        completion["kind"] = completion_matches[0] if len(completion_matches) == 1 else None
    return task, message, blocked or test_hold, inherited


def failure(event, transcript_completion=None):
    output = event.get("tool_response")
    if isinstance(output, dict):
        signals = []
        if "isError" in output:
            if not isinstance(output["isError"], bool):
                return None
            signals.append(output["isError"])
        for key in ("exit_code", "exitCode"):
            if key in output and output[key] is not None:
                code = output[key]
                if not isinstance(code, int) or isinstance(code, bool):
                    return None
                signals.append(code != 0)
        if signals:
            verdict = signals[0] if all(value == signals[0] for value in signals) else None
            if verdict is not None and transcript_completion is not None and verdict != transcript_completion:
                return None
            return verdict
    return transcript_completion


def observe_only_handle(event, root, home, trial, *, project_cwds=()):
    """Observe one scoped PostToolUse event without normal task or provider side effects."""
    if event.get("hook_event_name") != "PostToolUse":
        return
    if event.get("agent_id"):
        trace(trial, event, "observe-only-classified", reason=None, failed=failure(event),
              blocked=False, bound=False, child=True)
        return
    cwd = Path(event.get("cwd") or "").resolve()
    if cwd != root and cwd not in set(project_cwds):
        return
    if any((p/".codex"/"NO_AUTO_AMP").exists() for p in {root, cwd}) or (workspace.notes_base(root)/"NO_AUTO_AMP").exists():
        return
    session = event.get("session_id", "")
    path = Path(event.get("transcript_path") or "").resolve()
    sessions = (home/"sessions").resolve()
    if os.name == "nt" and not path.is_relative_to(sessions) and path.is_file():
        for parent in path.parents:
            if parent.name.lower() == "sessions" and parent.samefile(sessions):
                candidate = (sessions/path.relative_to(parent)).resolve(strict=True)
                if candidate.samefile(path):
                    path = candidate
                break
    if (not session or not path.is_relative_to(sessions)
            or not path.name.endswith("-" + session + ".jsonl") or not path.is_file()):
        trace(trial, event, "observe-only-classified", reason=None, failed=None, blocked=True, bound=False)
        return
    updates, resumed = [], []
    completion = dict(session_id=session, turn_id=event.get("turn_id"), tool_use_id=event.get("tool_use_id"))
    task, message, blocked, inherited = observe(path, updates, resumed, completion=completion)
    reason = classify(message)
    if resumed and resumed[0] in RESUMABLE_FAILURES and message:
        reason = reason or resumed[0]
    if message:
        reason = reason or focus_signal(updates)
    trace(trial, event, "observe-only-classified", reason=None if blocked else reason,
          failed=failure(event, completion["kind"]), blocked=blocked, bound=bool(task))


def next_slot(folder, limit):
    markers = sorted(folder.glob("consultation*.once"))
    receipts = list(folder.glob("consultation*.jsonl"))
    if len(markers) != len(receipts) or len(markers) >= min(limit, consult.CONSULTATION_LIMIT):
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
                or r.get("provider") not in ("codex", "openai-api", "openrouter", "openai-compatible")
                or r["served_model"] != (r.get("profile") or {}).get("model")):
            return None
    return len(markers)+1


def checkpoint_signal(scratch, reason):
    """Require a prepared, matching decision for participating task signals."""
    from checkpoints import participates
    if not participates(scratch):
        return None, None
    data = json.loads(scratch.with_name("auto-decision.json").read_bytes())
    if not isinstance(data, dict) or data.get("reason") != reason:
        raise ValueError("Automatic signal does not match checkpoint")
    event = data.get("event")
    decision = consult.checkpoint_decision(scratch, event)
    if (decision.get("status") != "CONSULT_REQUIRED" or decision.get("tier") not in ("routine", "strong")
            or not isinstance(event.get("question"), str) or not event["question"].strip()):
        raise ValueError("Automatic checkpoint does not authorize consultation")
    return event, decision["tier"]


def tier_for(reason):
    return "routine"


def project_scope(cwd, project_root=None, project_cwds=(), legacy=None):
    if project_root is not None and legacy is not None:
        raise ValueError("Use either --project-root or a legacy positional root")
    if project_cwds and project_root is None:
        raise ValueError("--project-cwd requires --project-root")
    if project_root is not None and not Path(project_root).is_absolute():
        raise ValueError("--project-root must be an absolute path")
    if any(not Path(value).is_absolute() for value in project_cwds):
        raise ValueError("Each --project-cwd must be an absolute path")
    root = Path(project_root or legacy or cwd).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Project root must be an existing directory")
    nested = {Path(value).resolve(strict=True) for value in project_cwds}
    if any(value == root or not value.is_relative_to(root) for value in nested):
        raise ValueError("Each --project-cwd must be an exact nested path under --project-root")
    if any(not value.is_dir() for value in nested):
        raise ValueError("Each --project-cwd must be an existing directory")
    allowed = {root, *nested}
    return root, allowed, Path(cwd).resolve() in allowed


def canonical_cwd(value):
    if not isinstance(value, str) or not value.strip():
        return None
    path = str(Path(value).resolve())
    if os.name == "nt" and path.startswith("\\\\?\\"):
        path = path[4:]
    return os.path.normcase(os.path.normpath(path))


def prefinish_trial_scope(event, home, task, now):
    """Return a one-shot scope key only for an exact, short-lived local trial."""
    session = event.get("session_id")
    cwd = canonical_cwd(event.get("cwd"))
    if not isinstance(session, str) or not session.strip() or not cwd or not isinstance(task, str):
        return None
    try:
        scope = json.loads((home / "amp-prefinish-scope.json").read_bytes())
    except (OSError, ValueError, TypeError):
        return None
    required = {"enabled", "session_id", "cwd", "task_id", "expires_at", "allow_one_diagnostic"}
    expiry = scope.get("expires_at") if isinstance(scope, dict) else None
    if (not isinstance(scope, dict) or set(scope) != required
            or scope.get("enabled") is not True or scope.get("allow_one_diagnostic") is not True
            or scope.get("session_id") != session or canonical_cwd(scope.get("cwd")) != cwd
            or scope.get("task_id") != task
            or not isinstance(expiry, (int, float)) or isinstance(expiry, bool)
            or not now < expiry <= now + 900):
        return None
    identity = json.dumps([session, cwd, task, expiry], separators=(",", ":")).encode()
    return hashlib.sha256(identity).hexdigest()


def trusted_child_transcript(event, home, agent_id):
    """Resolve only the child transcript bound to the trusted sessions root."""
    raw = event.get("transcript_path")
    if not isinstance(raw, str) or not raw.strip():
        return None
    path = Path(raw).resolve()
    sessions = (home / "sessions").resolve()
    if os.name == "nt" and not path.is_relative_to(sessions) and path.is_file():
        for parent in path.parents:
            if parent.name.lower() == "sessions" and parent.samefile(sessions):
                candidate = (sessions / path.relative_to(parent)).resolve(strict=True)
                if candidate.samefile(path):
                    path = candidate
                break
    if (not path.is_relative_to(sessions) or not path.is_file()
            or not path.name.endswith("-" + agent_id + ".jsonl")):
        return None
    return path


def child_transcript_failure_kind(event, home, agent_id):
    """Match exact completed command metadata; never inspect stored body fields."""
    turn_id = event.get("turn_id")
    tool_id = event.get("tool_use_id")
    if not isinstance(turn_id, str) or not turn_id or not isinstance(tool_id, str) or not tool_id:
        return None
    path = trusted_child_transcript(event, home, agent_id)
    if path is None:
        return None
    matches = []
    try:
        with path.open("r", encoding="utf8") as stream:
            for line in stream:
                try:
                    record = json.loads(line)
                except (ValueError, TypeError):
                    return None
                if (not isinstance(record, dict)
                        or record.get("type") not in ("response_item", "event_msg")):
                    continue
                item = record.get("payload")
                if (not isinstance(item, dict) or item.get("type") != "item_completed"
                        or item.get("thread_id") != agent_id or item.get("turn_id") != turn_id):
                    continue
                completed = item.get("item")
                if (not isinstance(completed, dict) or completed.get("type") != "CommandExecution"
                        or completed.get("id") != tool_id):
                    continue
                code = completed.get("exit_code")
                status = completed.get("status")
                if not isinstance(code, int) or isinstance(code, bool):
                    return None
                if (status, code) == ("completed", 0):
                    matches.append("success")
                elif status == "failed" and code != 0:
                    matches.append("failure")
                else:
                    return None
    except OSError:
        return None
    return matches[0] if len(matches) == 1 else None


def child_failure_kind(event, home=None, agent_id=None):
    """Use only structured status metadata; never inspect child tool text."""
    output = event.get("tool_response")
    if not isinstance(output, dict):
        return child_transcript_failure_kind(event, home, agent_id) if home is not None else None
    if output.get("isError") is True:
        return "failure"
    for key in ("exit_code", "exitCode"):
        code = output.get(key)
        if isinstance(code, int) and not isinstance(code, bool):
            return "failure" if code != 0 else "success"
    if output.get("isError") is False:
        return "success"
    return child_transcript_failure_kind(event, home, agent_id) if home is not None else None


def child_guidance_kind(ambiguous, recovery_status):
    if not isinstance(ambiguous, bool) or recovery_status not in (
            "authorized_available", "permission_missing", "exhausted"):
        return None
    if ambiguous:
        return "ambiguity"
    if recovery_status == "authorized_available":
        return "recovery"
    return "permission" if recovery_status == "permission_missing" else "exhausted"


def child_scope(event, root, home, now):
    """Load one exact, explicit local child scope without reading transcripts."""
    agent_id = event.get("agent_id")
    session = event.get("session_id")
    cwd = canonical_cwd(event.get("cwd"))
    if not all(isinstance(value, str) and value.strip() for value in (agent_id, session)) or not cwd:
        return None
    scope_path = home / "amp-child-scope.json"
    try:
        scope = json.loads(scope_path.read_bytes())
    except (OSError, ValueError, TypeError):
        return None
    required = {"enabled", "parent_session_id", "agent_id", "cwd", "task_id", "expires_at",
                "ambiguity", "recovery_status"}
    if (not isinstance(scope, dict) or set(scope) != required or scope.get("enabled") is not True
            or scope.get("parent_session_id") != session or scope.get("agent_id") != agent_id
            or canonical_cwd(scope.get("cwd")) != cwd):
        return None
    task = scope.get("task_id")
    expiry = scope.get("expires_at")
    if (not isinstance(task, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", task)
            or not isinstance(expiry, (int, float)) or isinstance(expiry, bool)
            or not now < expiry <= now + CHILD_SCOPE_MAX_SECONDS):
        return None
    guidance = child_guidance_kind(scope.get("ambiguity"), scope.get("recovery_status"))
    if guidance is None:
        return None
    if (Path(root) / ".codex" / "NO_AUTO_AMP").exists():
        return None
    if (Path(cwd) / ".codex" / "NO_AUTO_AMP").exists() or (workspace.notes_base(Path(root)) / "NO_AUTO_AMP").exists():
        return None
    scratch = workspace.paths(Path(root), task, workspace.notes_base(Path(root)))[1]
    if not scratch.is_file():
        return None
    tool_id = event.get("tool_use_id")
    if not isinstance(tool_id, str) or not tool_id.strip():
        return None
    return dict(parent_session_id=session, agent_id=agent_id, cwd=cwd, task_id=task,
                expires_at=expiry, tool_use_id=tool_id, guidance=guidance,
                outcome=child_failure_kind(event, home, agent_id))


def handle_child(event, root, home, now=time.time):
    """Terminal local-only path for explicitly scoped child tool events."""
    scope = child_scope(event, root, home, now())
    if not scope or scope["outcome"] is None:
        return
    key = hashlib.sha256(json.dumps(
        [scope["parent_session_id"], scope["agent_id"], scope["cwd"], scope["task_id"], scope["expires_at"]],
        separators=(",", ":")).encode()).hexdigest()
    folder = home / "amp-child-escalation"
    folder.mkdir(parents=True, exist_ok=True)
    lock = folder / (key + ".lock")
    try:
        with lock.open("x", encoding="utf8"):
            pass
    except FileExistsError:
        return
    try:
        statefile = folder / (key + ".json")
        state = {}
        if statefile.exists():
            try:
                state = json.loads(statefile.read_bytes())
            except (OSError, ValueError, TypeError):
                return
        if not isinstance(state, dict):
            return
        seen = state.get("seen_tool_use_ids", [])
        if not isinstance(seen, list) or scope["tool_use_id"] in seen:
            return
        if len(seen) >= 64:
            return
        seen = (seen + [scope["tool_use_id"]])[-64:]
        failures = state.get("consecutive_failures", 0)
        if not isinstance(failures, int) or isinstance(failures, bool) or failures < 0:
            return
        emitted = state.get("guidance_emitted", [])
        if "guidance_emitted" not in state and state.get("diagnostic_emitted") is True:
            emitted = ["escalation"]
        if (not isinstance(emitted, list)
                or any(value not in ("recovery", "escalation") for value in emitted)):
            return
        phase = state.get("recovery_phase")
        if phase is None:
            if "escalation" in emitted:
                phase = "escalated"
            elif "recovery" in emitted:
                phase = "guided"
                failures = 0
            else:
                phase = "initial"
        if phase not in ("initial", "guided", "escalated"):
            return
        if scope["outcome"] == "success":
            failures = 0
        else:
            failures += 1
        guidance = scope["guidance"]
        history_key = "recovery" if guidance == "recovery" else "escalation"
        explicit_escalation = guidance != "recovery" and history_key not in emitted
        budget_escalation = phase == "guided" and failures >= 2 and "escalation" not in emitted
        should_emit = (scope["outcome"] == "failure" and
                       (explicit_escalation and (failures >= 2 or phase == "guided")
                        or budget_escalation))
        recovery_emitted = (scope["outcome"] == "failure" and guidance == "recovery"
                            and phase == "initial" and failures >= 2 and "recovery" not in emitted)
        if recovery_emitted:
            phase = "guided"
            failures = 0
        elif should_emit:
            phase = "escalated"
        emitted_key = "escalation" if budget_escalation else history_key
        updated_history = emitted + ([emitted_key] if should_emit else [])
        if recovery_emitted:
            updated_history = updated_history + ["recovery"]
        updated = dict(schema_version=1, parent_session_id=scope["parent_session_id"],
                       agent_id=scope["agent_id"], cwd=scope["cwd"], task_id=scope["task_id"],
                       expires_at=scope["expires_at"], seen_tool_use_ids=seen,
                       consecutive_failures=failures, guidance_emitted=updated_history,
                       recovery_phase=phase)
        statefile.write_text(json.dumps(updated), encoding="utf8")
        if should_emit:
            return CHILD_RECOVERY_ESCALATION if budget_escalation else CHILD_ESCALATION_GUIDANCE[guidance]
        if recovery_emitted:
            return CHILD_RECOVERY_GUIDANCE
    finally:
        lock.unlink(missing_ok=True)


def installed_ask(packet, marker, attachments, journal, *, tier="routine", trial=None, event=None, checkpoint=None):
    paid = trial is not None and tier == "routine"
    env = trial_env() if paid else None
    binary = Path.home()/".cargo"/"bin"/("amp.exe" if os.name == "nt" else "amp")

    def run(args, data=None):
        if paid and args[0] == "run":
            if "--model" not in args or args[args.index("--model")+1] != "minimax/minimax-m4":
                raise ValueError("unexpected trial model")
            ticket = reserve(trial, event["session_id"])
            if not ticket:
                raise ValueError("shared trial limit reached")
            trace(trial, event, "reserved", ticket=ticket.name)
        result = subprocess.run([str(binary), *args], input=data, stdout=subprocess.PIPE, env=env,
                              cwd=marker.parent)
        if trial and args[:2] == ["config", "resolve"] and not result.returncode:
            route = json.loads(result.stdout)
            expected = ("openrouter", "minimax/minimax-m4") if paid else ("codex", "gpt-6.3-astra")
            if (route.get("provider"), route.get("model")) != expected:
                raise ValueError("unexpected trial route")
        return result

    options = {"run": run}
    if "tier" in inspect.signature(consult.consult).parameters:
        options["tier"] = tier
    if checkpoint is not None:
        options["checkpoint"] = checkpoint
    return consult.consult(packet, marker, attachments, journal, **options)


def no_match(event, output):
    """Only a standalone search with a documented no-match status is routine."""
    field = thread_guard.SHELL_FIELDS.get(event.get("tool_name"))
    data = event.get("tool_input")
    if not field or not isinstance(data, dict):
        return False
    if isinstance(output, str) and re.search(r"(?:Process exited with code |Exit code: )1\b", output[:1500]):
        output = {"exit_code": 1}
    if not isinstance(output, dict):
        return False
    if output.get("exit_code", output.get("exitCode")) != 1 or output.get("stderr") or output.get("error"):
        return False
    args = thread_guard.shell_args(data.get(field))
    return bool(args and args[0] in ("rg", "grep", "rg.exe", "grep.exe"))


def detection_failure(event):
    output = event.get("tool_response")
    if no_match(event, output):
        return False
    if isinstance(output, dict):
        return (output.get("isError") is True or output.get("exit_code") not in (None, 0)
                or output.get("exitCode") not in (None, 0))
    return bool(re.search(r"(?:Process exited with code |Exit code: |exit_code[\"']?:\s*)-?[1-9]\d*\b", str(output)[:1500]))


def detect(event, home, cwd, now):
    """Observe the active turn without reading a transcript or creating a task."""
    session = thread_guard.ident(event.get("session_id"))
    turn = thread_guard.ident(event.get("turn_id"))
    key = event.get("tool_use_id")
    folder = home / "amp-thread-guard"
    if not session or not turn or not key or not (folder / thread_guard.state_path(session).name).is_file():
        return
    with thread_guard.locked(session, folder) as (path, state):
        root = state["records"]["root"]
        if (state["version"] != 1 or state["session"] != session or Path(state["cwd"]) != cwd
                or state["mode"] != "work" or state.get("detection_blocked")
                or root["generation"] != state["generation"] or root["tool_turn"] != turn
                or turn in root.get("stale_warnings", ())):
            return
        scope = [state["generation"], turn]
        prior = state.get("detection", {})
        if prior.get("scope") != scope:
            prior = {}
        failed = detection_failure(event)
        if not prior and not failed:
            return
        operation = json.dumps([event.get("tool_name"), event.get("tool_input")], sort_keys=True)
        signature = hashlib.sha256(operation.encode()).hexdigest()
        same = signature == prior.get("signature")
        if not failed:
            if same:
                state.pop("detection", None)
                thread_guard.save(path, state)
            return
        stamp = now()
        if same and 0 <= stamp - prior["seen"] <= 900:
            if key == prior["first"] or prior["warned"]:
                return
            prior.update(warned=True, seen=stamp)
            thread_guard.save(path, state)
            return "AMP detected a repeated failure. Check the failed assumption before another fix. No dispatch."
        state["detection"] = dict(scope=scope, first=key, signature=signature, seen=stamp, warned=False)
        thread_guard.save(path, state)


def handle(event, root, home=HOME, ask=installed_ask, now=time.time, *, project_cwds=(), live=True,
           trial=None, observe_only=False):
    if observe_only or observe_only_requested(trial):
        if observe_only_scope(trial, event, now):
            return observe_only_handle(event, root, home, trial, project_cwds=project_cwds)
        return
    if event.get("hook_event_name") != "PostToolUse":
        return
    if event.get("agent_id"):
        return handle_child(event, root, home, now) if live else None
    cwd = Path(event["cwd"]).resolve()
    if cwd != root and cwd not in set(project_cwds):
        return
    if any((p/".codex"/"NO_AUTO_AMP").exists() for p in {root, cwd}):
        return
    path = Path(event.get("transcript_path") or "").resolve()
    session = event.get("session_id", "")
    sessions = (home/"sessions").resolve()
    # Desktop restoration can use a Windows extended drive path for the
    # transcript and a regular drive path for CODEX_HOME. Require identity.
    if os.name == "nt" and not path.is_relative_to(sessions) and path.is_file():
        for parent in path.parents:
            if parent.name.lower() == "sessions" and parent.samefile(sessions):
                candidate = (sessions / path.relative_to(parent)).resolve(strict=True)
                if candidate.samefile(path):
                    path = candidate
                    trace(trial, event, "session-alias")
                break
    if (not session or not path.is_relative_to(sessions)
            or not path.name.endswith("-" + session + ".jsonl") or not path.is_file()):
        trace(trial, event, "held-transcript", exists=path.is_file(), inside=path.is_relative_to(sessions))
        return
    if not live and not trial:
        base = workspace.notes_base(root)
        if (base / "NO_AUTO_AMP").exists():
            return
        # Only an explicit product audit needs the transcript's task binding.
        tasks = [workspace.paths(project, "audit", base)[1].parents[1] for project in {cwd, root}]
        if not any(next(folder.glob("*/" + product_quality.MANIFEST), None) for folder in tasks):
            return detect(event, home, cwd, now)
    updates, resumed = [], []
    correction = [] if trial else None
    prefinish = []
    completion = dict(session_id=session, turn_id=event.get("turn_id"), tool_use_id=event.get("tool_use_id"))
    task, message, blocked, inherited = observe(path, updates, resumed, correction, prefinish, completion)
    if not live and not trial and not any(
            task and (folder / task / product_quality.MANIFEST).is_file() for folder in tasks):
        return detect(event, home, cwd, now)
    outcome = failure(event, completion["kind"])
    trace(trial, event, "observed", blocked=blocked, bound=bool(task))
    if blocked or (workspace.notes_base(root)/"NO_AUTO_AMP").exists():
        return
    reason = classify(message)
    if resumed and resumed[0] in RESUMABLE_FAILURES and message:
        reason = reason or resumed[0]
    if trial and message:
        reason = reason or focus_signal(updates)
    trace(trial, event, "classified", reason=reason, failed=outcome)
    # Never switch ledgers mid-thread. A fresh session with no kickoff gets one
    # only on the first relevant signal. Later successes must also reach it.
    fallback = "auto-" + hashlib.sha256(session.encode()).hexdigest()[:24]
    prior = workspace.paths(root, fallback, workspace.notes_base(root))[1]
    if prior.exists() and task and task != fallback and any(prior.parent.glob("consultation*")):
        return "Reconcile the earlier automatic Amp ledger " + fallback + " before another consultation." if reason else None
    if not task and not inherited:
        task = fallback
        if not prior.exists() and (reason or outcome is True):
            workspace.scaffold(root, task, workspace.notes_base(root))
    candidates = [workspace.paths(project, task, workspace.notes_base(root))[1]
                  for project in {cwd, root} if task]
    found = [p for p in candidates if p.is_file()]
    if len(found) != 1:
        if reason or outcome is True:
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
        if outcome is True:
            if t - state.get("seen", t) > 900:
                state.pop("start", None)
                state.pop("failed", None)
            if signature == state.get("failed"):
                reason = reason or "repeat"
            if t - state.setdefault("start", t) >= 900:
                reason = reason or "stall"
            state.update(failed=signature, seen=t)
        elif outcome is False:
            # Any verified command success breaks the sustained-stall window.
            # Keep a different failed command's short exact-retry evidence.
            state.pop("start", None)
            if signature == state.get("failed"):
                state.pop("failed", None)
                state.pop("seen", None)
        statefile.write_text(json.dumps(state))
        trace(trial, event, "checked", reason=reason, duplicate=reason in state.get("handled", []))
        prefinish_key = prefinish_trial_scope(event, home, task, now())
        if prefinish_key:
            notes = scratch.read_text(encoding="utf8")
            if (re.search(r"(?im)^\s*(?:PAUSED|COMPLETE|NO_DISPATCH)\b|active journal|unknown dispatch", notes)
                    or list(folder.glob("*journal*"))):
                return
            if state.get("prefinish_emitted") == prefinish_key or not prefinish:
                return
            state["prefinish_emitted"] = prefinish_key
            statefile.write_text(json.dumps(state))
            trace(trial, event, "local-prefinish")
            return PREFINISH_REMINDER
        if correction and message and live and not reason and not state.get("counterexample_prompted"):
            if re.search(r"(?im)^\s*(?:PAUSED|COMPLETE|NO_DISPATCH)\b", scratch.read_text(encoding="utf8")):
                return
            state["counterexample_prompted"] = True
            statefile.write_text(json.dumps(state))
            trace(trial, event, "local-reminder", correction_after_pass=True)
            return ("Reproduce the reported false pass with a counterexample before changing the check. "
                    "Retest that example and a valid control, within the authorized scope.")
        if (resumed and resumed[0].startswith("local-") and message and not reason
                and live and not state.get("handled") and state.get("reminded") != resumed[0]):
            if re.search(r"(?im)^\s*(?:PAUSED|COMPLETE|NO_DISPATCH)\b", scratch.read_text(encoding="utf8")):
                return
            state["reminded"] = resumed[0]
            statefile.write_text(json.dumps(state))
            trace(trial, event, "local-reminder")
            return ("Run the promised test within the existing scope if still needed. Check the control "
                    "and report the result or a concrete blocker. Respect outstanding user approvals.")
        # PQG shares the task lock, state and allowance. An emitted local
        # reminder is not a handled consultation or successful review.
        manifest = folder / product_quality.MANIFEST
        inbox = folder / product_quality.INBOX
        if manifest.exists() or manifest.is_symlink() or inbox.is_dir():
            notes = scratch.read_text(encoding="utf8")
            stopped = bool(re.search(r"(?im)^\s*(?:PAUSED|COMPLETE)\b", notes))
            dispatch_held = bool(re.search(r"(?im)^\s*NO_DISPATCH\b|active journal|unknown dispatch", notes)
                                 or list(folder.glob("*journal*")))
            if not stopped:
                before = json.dumps(state, sort_keys=True)
                candidates = product_quality.observe_all(folder, root, state)
                overlap = reason if reason not in state.get("handled", []) else None
                slot = None
                if live and not dispatch_held and (any(c["ready"] for c in candidates)
                                                 or state.get("pqg_overlap") or any(
                                                     g.get("phase") in ("product-ready","plan-ready")
                                                     and not g.get("disposition")
                                                     for g in state.get("pqg_candidates", {}).values())):
                    try:
                        slot = next_slot(folder, CONSULTATION_LIMIT)
                    except (OSError, KeyError, TypeError, ValueError):
                        pass
                candidates = product_quality.eligibility(folder, root, state, bool(slot), candidates)
                valid = [c for c in candidates if c["candidate"] != "invalid" or not overlap]
                if valid:
                    # A ready, currently eligible joint decision gets one
                    # bounded grace period. Local-only/held candidates never
                    # consume or permanently suppress a real recovery reason.
                    ready = next((c for c in valid if c["ready"] and slot and c.get("eligible")), None)
                    if overlap and ready:
                        state.setdefault("pqg_overlap", {})[overlap] = {
                            "candidate": ready["candidate"], "started": t}
                    if json.dumps(state, sort_keys=True) != before:
                        statefile.write_text(json.dumps(state))
                    trace(trial, event, "local-product-quality-gate",
                          count=len(valid), ready=bool(ready))
                    return "\n".join(product_quality.reminder(c, can_consider=bool(slot and c.get("eligible")),
                                      stall=overlap if c is (ready or valid[0]) else None) for c in valid)
                joint = state.get("pqg_overlap", {}).get(overlap)
                if joint:
                    group = state.get("pqg_candidates", {}).get(joint["candidate"], {})
                    if group.get("disposition") == "reviewed":
                        state.setdefault("handled", []).append(overlap)
                        state["pqg_overlap"].pop(overlap, None)
                    elif (not dispatch_held and live and group.get("phase") in ("product-ready", "plan-ready")
                          and group.get("feedback", {}).get("disposition") not in ("deferred", "review-unavailable")
                          and t-joint["started"] < 60
                          and (group.get("consultation") or slot)):
                        if json.dumps(state, sort_keys=True) != before:
                            statefile.write_text(json.dumps(state))
                        return
                    else:
                        state["pqg_overlap"].pop(overlap, None)
                if json.dumps(state, sort_keys=True) != before:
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
        slot = next_slot(folder, CONSULTATION_LIMIT)
        if slot is None:
            return "Automatic Amp held. Check allowance, markers and prior receipts. Do not retry automatically."
        evidence, goal = weak_packet(message) if reason == "weak" else (
            FACTS[reason],
            "What smallest reversible test separates a shared cause from a local failure before another change? "
            "Challenge the approach. Give a control, predictions and an inconclusive result.",
        )
        goal = ("Objective: Recover the stalled task.\n"
                "Proposed approach: Compare one reversible change against a working control.\n"
                "Unresolved question: " + goal)
        packet = dict(schema_version=1, operation="ask", payload={}, evidence=[evidence],
                      goal=goal,
                      constraints=["Use only these observations. Unknown details stay unknown. No patch. Keep unrelated inputs fixed."])
        try:
            checkpoint, checkpoint_tier = checkpoint_signal(scratch, reason)
        except (OSError, ValueError, TypeError, KeyError):
            return ("Amp detected " + reason + ". Check the local assumption and prepare a matching "
                    "auto-decision.json checkpoint beside " + str(scratch) + " before any consultation. No dispatch.")
        tier = checkpoint_tier or tier_for(reason)
        if checkpoint is not None:
            packet["evidence"].append("Checkpoint problem: " + checkpoint["problem"])
            if tier == "strong":
                packet["evidence"].append("Proposed choice: " + checkpoint["choice"])
            packet["evidence"].append("Checkpoint question: " + checkpoint["question"])
        if trial and tier == "routine":
            if not os.environ.get("OPENROUTER_API_KEY") or (trial/"reservation-3.json").exists():
                trace(trial, event, "held-key-or-budget")
                return "Routine trial held due to unavailable credential or budget. Do not retry."
        state["pending"] = reason
        statefile.write_text(json.dumps(state))
        options = {"tier": tier, "trial": trial, "event": event} if ask is installed_ask else {}
        if checkpoint is not None and ask is installed_ask:
            options["checkpoint"] = checkpoint
        report = ask(json.dumps(packet).encode(), folder/f"consultation.{slot:02}.once", [], None, **options)
        status = report["state"]
        trace(trial, event, status, reason=reason, model=report.get("model"), receipt=report["receipt_file"])
        if status == "advice-pending-verification":
            state.pop("pending")
            state.setdefault("handled", []).append(reason)
            statefile.write_text(json.dumps(state))
        with scratch.open("a", encoding="utf8") as f:
            f.write(f"\nAuto Amp {slot:02} | {reason} | {status} | {report['receipt_file']} | {report.get('response_file', '')}\n")
        if status != "advice-pending-verification":
            return f"Amp {status}. No verified advice. Reconcile before another dispatch."
        advisor = report.get("model") or consult.MODEL
        return (f"Amp consulted {advisor} automatically for task {task} in slot {slot:02}. Keep this same ledger. Treat this as a hypothesis. Verify before editing, "
                "run the smallest safe check now if authorized. Compare a working control. Record the suggested test and prediction in scratch. Run it or explain why it is unsuitable. If the result fails, run at most one additional safe diagnostic if already authorized. Then report the result. Respect stop requests and pending approvals. Record the outcome or concrete blocker. Advice follows:\n" + report["advice"])
    finally:
        lock.unlink()


if __name__ == "__main__":
    observe_only = False
    explicit_observe_only = False
    trial = None
    try:
        parser = argparse.ArgumentParser(allow_abbrev=False)
        parser.add_argument("legacy", type=Path, nargs="?")
        parser.add_argument("--mode", choices=("detect", "selected", "all"), default="detect")
        parser.add_argument("--project-root", type=Path)
        parser.add_argument("--project-cwd", action="append", type=Path, default=[])
        parser.add_argument("--observe-only", action="store_true",
                            help="observe only when the exact unexpired passive scope matches")
        args = parser.parse_args()
        if args.mode == "selected" and args.project_root is None:
            raise ValueError("selected mode requires --project-root")
        root_override = args.project_root or args.legacy
        if args.project_cwd and args.project_root is None:
            raise ValueError("--project-cwd requires --project-root")
        explicit_observe_only = args.observe_only
        event = json.load(sys.stdin)
        cwd = Path(event.get("cwd") or "").resolve()
        root, allowed_cwds, in_scope = project_scope(
            cwd, args.project_root, args.project_cwd, legacy=args.legacy)
        nested_cwds = allowed_cwds - {root}
        if explicit_observe_only:
            trial = HOME/"amp-luna-trial"
            observe_only = observe_only_scope(trial, event)
            if not observe_only or not in_scope:
                context = None
            else:
                context = handle(event, root, project_cwds=nested_cwds, live=False,
                                 trial=trial, observe_only=True)
        else:
            live = bool(in_scope and (args.mode == "all" or
                        (args.mode == "selected" and root_override is not None)))
            trial = trial_for(event)
            observe_only = observe_only_requested(trial)
            if trial and not observe_only:
                trace(trial, event, "entry", agent=bool(event.get("agent_id")), transcript=bool(event.get("transcript_path")))
            context = handle(event, root, project_cwds=nested_cwds, live=live,
                             trial=trial, observe_only=observe_only)
            if trial and not observe_only:
                trace(trial, event, "returned" if context else "quiet")
    except Exception as error:
        if "trial" in globals() and trial and not observe_only:
            trace(trial, event, "error", kind=type(error).__name__)
        context = None if explicit_observe_only else "Automatic Amp could not verify state. Check task binding and receipts before retrying."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": context}} if context else {}))
