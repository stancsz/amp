"""Advisory completion check and explicitly scoped research warning."""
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
    import workspace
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
    note("warning")
    return {"systemMessage": "AMP warning: The scoped check appears unfinished."}


def missing_evidence(stream, turn):
    """Best effort only. Match CLI reads to their output in this turn."""
    active = work = delegated = False
    complete, verified, assignments = set(), set(), set()
    calls = {}
    pending = set()
    late = False
    for line in stream:
        if b'"turn_context"' in line[:160]:
            active = json.loads(line)["payload"].get("turn_id") == turn
            continue
        if not active or b'"response_item"' not in line[:160]:
            continue
        item = json.loads(line)["payload"]
        kind, key = item.get("type"), item.get("call_id")
        if kind in ("function_call", "custom_tool_call"):
            name = item.get("name", "").split(".")[-1]
            command = item.get("input") or item.get("arguments") or ""
            if name in ("spawn_agent", "followup_task", "send_message", "send_input"):
                delegated, verified, complete = True, set(), set()
            if pending and (name in ("apply_patch", "spawn_agent", "followup_task")
                            or re.search(r"\b(?:apply_patch|Set-Content|write_text|write_bytes)\b", command, re.I)):
                late = True
            if name == "apply_patch" or re.search(
                    r"\b(?:apply_patch|Set-Content|Add-Content|Out-File|write_text|write_bytes)\b"
                    r"|thread_guard\.py\S*\s+plan\b|\bamp(?:\.exe)?[^\w]{1,4}task append\b", command, re.I):
                work, complete = True, set()
            if re.search(r"\bamp(?:\.exe)?[^\w]{1,4}swarm (?:task|assign|submit|verify)\b", command):
                delegated, verified, complete = True, set(), set()
            if key:
                calls[key] = re.findall(r"\bamp(?:\.exe)?[^\w]{1,4}(task show|swarm tasks)\b", command)
                if re.search(r"consult\.py.*--decision-event|checkpoints\.py.*\b(?:evaluate|record)\b", command):
                    calls[key].append("checkpoint")
        elif kind in ("function_call_output", "custom_tool_call_output") and calls.get(key):
            for row in str(item.get("output", "")).splitlines():
                if not row.startswith("{"):
                    continue
                try:
                    data = json.loads(row)
                except ValueError:
                    continue
                if not isinstance(data, dict):
                    continue
                if "checkpoint" in calls[key] and data.get("tier") == "strong":
                    checkpoint = data.get("checkpoint")
                    if isinstance(checkpoint, str) and checkpoint:
                        work = True
                        if data.get("status") == "CONSULTED":
                            pending.discard(checkpoint)
                        else:
                            pending.add(checkpoint)
                if data.get("schema_version") != 1:
                    continue
                if "task show" in calls[key] and data.get("outcomes"):
                    work = True
                    complete = set(data["outcomes"]) if data.get("decision") == "COMPLETE" else set()
                if "swarm tasks" in calls[key] and data.get("status") == "ok":
                    assignments = set(data["result"])
                    verified = {name for name, t in data["result"].items()
                                if t.get("owner") and t.get("status") == "verified"
                                and t.get("verification")}
    if not active or not (work or delegated):
        return False
    linked = complete & assignments
    return late or bool(pending) or not complete or (delegated and (not linked or not linked <= verified))


def reminder(event, home):
    if (event.get("hook_event_name") != "Stop" or event.get("agent_id")
            or event.get("stop_hook_active", False)):
        return {}
    import workspace
    cwd = Path(event["cwd"]).resolve(strict=True)
    if any((p/"NO_AUTO_AMP").exists() for p in (cwd/".codex", workspace.notes_base(cwd))):
        return {}
    sid, turn = str(UUID(event["session_id"])), str(UUID(event["turn_id"]))
    path = Path(event["transcript_path"]).resolve(strict=True)
    if not path.is_relative_to((home/"sessions").resolve(strict=True)) or not path.name.endswith("-"+sid+".jsonl"):
        return {}
    marker = home/"amp-warnings"/(sid + "-" + turn)
    if marker.exists():
        return {}
    with path.open("rb") as stream:
        # Bound Stop latency on long histories. Stay quiet without a turn boundary.
        size = stream.seek(0, 2)
        stream.seek(max(0, size - 4194304))
        if not missing_evidence(stream, turn):
            return {}
    marker.parent.mkdir(exist_ok=True)
    try:
        marker.touch(exist_ok=False)
    except FileExistsError:
        return {}
    return {"systemMessage": "Check for missing AMP evidence or late Astra advice. Please use $amp "
            "or $amp-swarm, check what already happened and redo only the missing steps."}


if __name__ == "__main__":
    try:
        event = json.load(sys.stdin)
        home = Path(os.environ.get("CODEX_HOME", Path.home()/".codex")).resolve()
        result = decide(event, home) or reminder(event, home)
    except Exception:
        result = {}
    print(json.dumps(result))
