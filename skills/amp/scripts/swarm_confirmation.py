"""Thread-bound, explicit human approval for AMP Swarm.

The Codex app-server supplies message roles and thread identity. The caller
cannot supply an approval transcript or a boolean grant.
"""
import hashlib
import json
import re
from pathlib import Path


def approval_proposal(cwd, journal, goal, resume=False, parallel=None, max_rounds=4, duration=3600,
                      checkpoint=None, checks=None, check_timeout=900, interval=300, detached=True):
    scope = {"cwd": str(Path(cwd).resolve()), "journal": str(Path(journal).resolve()),
             "goal": goal, "action": "resume" if resume else "launch",
             "parallel_with": parallel, "authority": "workspace implementation and verification",
             "max_rounds": max_rounds, "duration_seconds": duration, "checkpoint": checkpoint,
             "checks": checks, "check_timeout_seconds": check_timeout,
             "heartbeat_interval_seconds": interval}
    scope["execution"] = "detached" if detached else "foreground"
    digest = hashlib.sha256(json.dumps(scope, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return ("AMP Swarm approval " + digest + "\n" +
            json.dumps(scope, sort_keys=True, ensure_ascii=False) +
            "\nApprove this scope by replying approve.")


def _messages(thread):
    for turn in thread.get("turns", []):
        for item in turn.get("items", []):
            if item.get("type") == "userMessage":
                content = item.get("content", [])
                if not all(c.get("type") == "text" and isinstance(c.get("text"), str) for c in content):
                    yield "user", ""
                else:
                    yield "user", "\n".join(c["text"] for c in content)
            elif item.get("type") == "agentMessage" and item.get("phase") in (None, "final_answer"):
                yield "assistant", item.get("text", "")


def _receipt(thread, count):
    identities = []
    for turn in thread.get("turns", []):
        for item in turn.get("items", []):
            if item.get("type") == "userMessage" or (item.get("type") == "agentMessage" and item.get("phase") in (None, "final_answer")):
                if not turn.get("id") or not item.get("id"):
                    raise ValueError("detached approval requires Codex turn and message identities")
                identities.append((turn["id"], item["id"]))
    data = [list(_messages(thread))[:count], identities[:count]]
    return count, hashlib.sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


def verify_approval(thread, thread_id, cwd, journal, goal, resume=False, parallel=None,
                    max_rounds=4, duration=3600, checkpoint=None, checks=None, check_timeout=900, interval=300,
                    detached=True, continuation=None):
    if thread.get("id") != thread_id or not thread_id:
        return False
    if not thread.get("cwd") or Path(thread["cwd"]).resolve() != Path(cwd).resolve():
        return False
    messages = list(_messages(thread))
    if continuation is not None:
        count, digest = continuation
        if (len(messages) < count or any(role != "assistant" for role, _ in messages[count:]) or
                _receipt(thread, count)[1] != digest):
            return False
        messages = messages[:count]
    if len(messages) < 2 or messages[-1][0] != "user":
        return False
    # Match the entire response so conditions, negations and extra instructions
    # cannot be silently interpreted as an unconditional grant.
    if not re.fullmatch(r"(?:approve|i approve|yes|yes,\s*approve|i approve,\s*launch it|approve,\s*launch it)[.!]?",
                        messages[-1][1].strip(), flags=re.IGNORECASE):
        return False
    proposal = approval_proposal(cwd, journal, goal, resume, parallel, max_rounds, duration, checkpoint,
                                 checks, check_timeout, interval, detached)
    # Exact blocked-goal reminders do not change the pending proposal.
    reminders = {
        "The Swarm is ready but has not launched. I’m waiting for your **approve** reply to the scoped proposal above.",
        "**Swarm has not launched.** The goal is blocked pending your explicit approval.\n\n"
        "Reply **approve** to authorize the scoped live run above. I’ll then launch the workers and show actual progress.",
    }
    for role, message in reversed(messages[:-1]):
        if role != "assistant":
            return False
        if message.strip() in reminders:
            continue
        return proposal in message
    return False


def confirm_launch(thread_id, cwd, journal, goal, resume=False, parallel=None,
                   max_rounds=4, duration=3600, checkpoint=None, checks=None, check_timeout=900, interval=300,
                   detached=False):
    if not thread_id:
        return False
    from swarm_codex import Codex
    with Codex(cwd, check_windows=False) as host:
        thread = host.read_thread(thread_id)
    return verify_approval(thread, thread_id, cwd, journal, goal, resume, parallel, max_rounds, duration,
                           checkpoint, checks, check_timeout, interval, detached)


def detached_approval(thread_id, *scope, continuation=None):
    """Return a receipt for the exact approved message prefix, or None."""
    if not thread_id:
        return None
    from swarm_codex import Codex
    with Codex(scope[0], check_windows=False) as host:
        thread = host.read_thread(thread_id)
    if not verify_approval(thread, thread_id, *scope, detached=True, continuation=continuation):
        return None
    if continuation is not None:
        return continuation
    messages = list(_messages(thread))
    return _receipt(thread, len(messages))

def report_present(thread, thread_id, cwd, report):
    if thread.get("id") != thread_id or not thread.get("cwd") or Path(thread["cwd"]).resolve() != Path(cwd).resolve():
        return False
    return any(item.get("type") == "agentMessage" and item.get("text") == report
               for turn in thread.get("turns", []) for item in turn.get("items", []))
