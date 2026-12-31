"""One explicitly scoped, read-only follow-up for an unfinished task."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from uuid import UUID

# Codex invokes hooks with -I, which excludes the script directory.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import workspace

HOLD = re.compile(
    r"\b(?:stop|pause|blocked|blocker|approval|permission|waiting|awaiting|"
    r"need (?:you|your)|missing (?:input|access)|please (?:provide|send|upload)|"
    r"if you|when you|cannot proceed|cannot continue|do not continue|"
    r"no further|no safe|user input|handoff pending|budget exhausted)\b", re.I)
OPEN = re.compile(
    r"\b(?:still (?:fails?|broken|fragmented|unverified|unresolved)|"
    r"remains? (?:unverified|unresolved|broken|fragmented)|rejected|did not improve|"
    r"doesn['\u2019]t fix|failed|no meaningful improvement|not yet verified)\b", re.I)
NEXT = re.compile(
    r"\b(?:next (?:safe |useful |smallest )?(?:test|step|check|diagnostic|measurement)|"
    r"I(?: will|['\u2019]ll) (?:check|measure|verify|compare|test|inspect))\b", re.I)
REASON = ("The scoped check is unfinished. Within the original request, perform at most one "
          "read-only comparison using existing local evidence and a working control. "
          "No edits, builds, external calls, spending or new permissions. Respect any stop "
          "or pending user decision. If unavailable, report the precise missing evidence. "
          "Report the result and finish.")


def unchanged_request(path, turn, digest):
    """Reject a different turn, extra prompts, steering or missing delegation."""
    active = found = False
    with path.open("rb") as stream:
        for line in stream:
            if b'"turn_context"' in line[:160]:
                active = json.loads(line)["payload"].get("turn_id") == turn
                continue
            if not active:
                continue
            if b'"event_msg"' in line[:160] and b'"user_message"' in line[:300]:
                return False
            if b'"response_item"' not in line[:160]:
                continue
            item = json.loads(line)["payload"]
            if item.get("role") == "user":
                return False
            if (item.get("type"), item.get("namespace"), item.get("name")) == (
                    "function_call_output", "codex_app", "send_message_to_thread"):
                match = re.search(r"<input>(.*?)</input>", item["output"], re.S)
                if found or not match or hashlib.sha256(match[1].strip().encode()).hexdigest() != digest:
                    return False
                found = True
    return active and found


def unchanged_direct_request(path, turn, digest):
    """Require one exact direct prompt in the current turn, with no steering."""
    active = found = context_seen = False
    with path.open("rb") as stream:
        for line in stream:
            if b'"turn_context"' in line[:160]:
                active = json.loads(line)["payload"].get("turn_id") == turn
                continue
            if not active:
                continue
            record = json.loads(line)
            item = record.get("payload", {})
            if record.get("type") == "event_msg" and item.get("type") == "user_message":
                return False
            if record.get("type") != "response_item":
                continue
            if (item.get("type") in ("function_call", "function_call_output")
                    and item.get("namespace") == "codex_app"
                    and item.get("name") == "send_message_to_thread"):
                return False
            if item.get("role") != "user":
                continue
            content = item.get("content")
            if not isinstance(content, list) or not content or any(
                    not isinstance(c, dict) or c.get("type") != "input_text"
                    or not isinstance(c.get("text"), str) for c in content):
                return False
            texts = [c["text"] for c in content]
            # Codex supplies these two context blocks before the initial prompt.
            if (not found and not context_seen and len(texts) == 2
                    and texts[0].startswith("# AGENTS.md instructions\n\n<INSTRUCTIONS>")
                    and texts[0].rstrip().endswith("</INSTRUCTIONS>")
                    and texts[1].startswith("<environment_context>")
                    and texts[1].rstrip().endswith("</environment_context>")):
                context_seen = True
                continue
            if found or len(texts) != 1 or hashlib.sha256(texts[0].encode()).hexdigest() != digest:
                return False
            found = True
    return active and found


def authorized_cwds(scope):
    """Return explicit v2/v3 cwd authority; ambiguous scopes fail closed."""
    if not (scope.get("scope_version") == 2 or
            scope.get("scope_version") == 3 and scope.get("request_kind") == "direct"):
        return None
    root_value = scope.get("root")
    values = scope.get("allowed_cwds")
    if (not isinstance(root_value, str) or not root_value
            or not isinstance(values, list) or not values
            or any(not isinstance(value, str) or not value for value in values)):
        return None
    root_path = Path(root_value)
    if not root_path.is_absolute():
        return None
    root = root_path.resolve(strict=True)
    if not root.is_dir():
        return None
    paths = []
    for value in values:
        path = Path(value)
        if not path.is_absolute():
            return None
        resolved = path.resolve(strict=True)
        if not resolved.is_dir() or (resolved != root and not resolved.is_relative_to(root)):
            return None
        if resolved in paths:
            return None
        paths.append(resolved)
    if root not in paths:
        return None
    return root, tuple(paths)


def decide(event, home, clock=time.time):
    if (event.get("hook_event_name") != "Stop" or event.get("agent_id")
            or event.get("stop_hook_active") is not False):
        return {}
    folder = home/"amp-luna-trial"
    config = folder/"range-stop.json"
    if not config.is_file() or config.is_symlink():
        return {}
    raw = config.read_bytes()
    scope = json.loads(raw)
    sid, turn = str(UUID(event["session_id"])), str(UUID(event["turn_id"]))
    if (scope.get("read_only") is not True or sid != scope["session_id"]
            or turn != scope["turn_id"] or not 0 < scope["until"] - clock() <= 3600):
        return {}
    authority = authorized_cwds(scope)
    if authority is None:
        return {}
    root, allowed_cwds = authority
    cwd = Path(event["cwd"]).resolve(strict=True)
    if (cwd not in allowed_cwds
            or any((p/".codex"/"NO_AUTO_AMP").exists() for p in (root, cwd))
            or (workspace.notes_base(root)/"NO_AUTO_AMP").exists()):
        return {}
    def note(status):
        if scope.get("record_decision") is True:
            with (folder/("stop-" + turn + ".jsonl")).open("a", encoding="utf8") as f:
                f.write(json.dumps({"at": clock(), "decision": status}) + "\n")

    note("entered")
    msg = event.get("last_assistant_message") or ""
    uncertain = scope.get("allow_uncertainty") is True and re.search(
        r"\b(?:remaining uncertainty|remains unclear|still uncertain|cannot yet determine|"
        r"(?:do(?:es)? not|doesn['\u2019]t|don['\u2019]t|cannot|can['\u2019]t) (?:yet )?"
        r"(?:prove|establish|verify|confirm|determine|rule out))\b", msg, re.I)
    if HOLD.search(msg) or not ((OPEN.search(msg) or uncertain) and NEXT.search(msg)):
        note("no-signal")
        return {}
    path = Path(event["transcript_path"]).resolve(strict=True)
    sessions = (home/"sessions").resolve(strict=True)
    if not path.name.endswith("-" + sid + ".jsonl"):
        return {}
    if not path.is_relative_to(sessions):
        parent = next((p for p in path.parents if p.name.lower() == "sessions" and p.samefile(sessions)), None)
        if not parent:
            return {}
        normal = (sessions/path.relative_to(parent)).resolve(strict=True)
        if not normal.is_relative_to(sessions) or not normal.samefile(path):
            return {}
        path = normal
    check_request = unchanged_direct_request if scope.get("scope_version") == 3 else unchanged_request
    if not check_request(path, turn, scope["prompt_sha256"]):
        note("request-mismatch")
        return {}
    if config.read_bytes() != raw or clock() >= scope["until"]:
        return {}
    try:
        (folder/("stop-" + turn + ".once")).touch(exist_ok=False)
    except FileExistsError:
        return {}
    note("continue")
    return {"decision": "block", "reason": REASON}


if __name__ == "__main__":
    try:
        result = decide(json.load(sys.stdin), Path(os.environ.get("CODEX_HOME", Path.home()/".codex")).resolve())
    except Exception:
        result = {}
    print(json.dumps(result))
