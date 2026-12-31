"""Bind AMP setup to Codex lifecycle identities. Hooks run synchronously.

A plan declaration records intent, not user approval. After setup Codex and AMP
retain responsibility for permissions, decisions and consultation budgets.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import sys
import tempfile
import time

HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "amp-thread-guard"
SCRIPT = Path(__file__).resolve()
ID = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
SLUG = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}\Z")
META = re.compile(r"[;&|<>\x60$\r\n!]")
READ_TOOLS = {"Read", "Glob", "Grep"}
SHELL_FIELDS = {"Bash": "command", "exec_command": "cmd", "shell_command": "command"}


def ident(value):
    return value if isinstance(value, str) and ID.fullmatch(value) else None


def state_path(session):
    return HOME / (hashlib.sha256(session.encode()).hexdigest() + ".json")


@contextmanager
def locked(session):
    HOME.mkdir(parents=True, exist_ok=True)
    path = state_path(session)
    lock = path.with_suffix(".lock")
    for _ in range(100):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            break
        except FileExistsError:
            time.sleep(.02)
    else:
        raise ValueError("Guard state is busy; inspect the lock")
    os.close(fd)
    try:
        yield path, json.loads(path.read_text(encoding="utf8")) if path.exists() else None
    finally:
        lock.unlink(missing_ok=True)


def save(path, state):
    fd, name = tempfile.mkstemp(dir=HOME, prefix=".guard-")
    temp = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as stream:
            json.dump(state, stream, sort_keys=True)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def fresh(session, cwd):
    return dict(version=1, session=session, cwd=cwd, generation=0, prompt_hash=None,
                mode="work", records={"root": dict(parent=None, generation=0, plan=None, tool_turn=None)},
                pending={})


def context(kind, message):
    return {"hookSpecificOutput": {"hookEventName": kind, "additionalContext": message}}


def deny(message):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": message}}


def guidance():
    return (
        "Load $amp. For tool work, declare once in a standalone shell call using the assigned task ID, "
        "goal and checks. Keep existing approvals, evidence and consultation limits. "
        "Continue automatically within scope. This grants no permission.\n"
        f'python -I -B "{SCRIPT.as_posix()}" plan --task example-task '
        "--goal 'Fix the retry behavior' --checks 'Retry regression passes'"
    )


def shell_args(command):
    if not isinstance(command, str) or len(command) > 40000 or META.search(command):
        return None
    try:
        return shlex.split(command, posix=True)
    except ValueError:
        return None


def plan_declaration(command):
    args = shell_args(command)
    if not args or args[0].lower() not in ("python", "python3", "py", Path(sys.executable).as_posix().lower()):
        return None
    index = 1
    while index < len(args) and args[index] in ("-I", "-B"):
        index += 1
    if len(args) != index + 8 or args[index + 1] != "plan":
        return None
    try:
        if Path(args[index]).resolve() != SCRIPT:
            return None
    except (OSError, ValueError):
        return None
    if args[index + 2::2] != ["--task", "--goal", "--checks"]:
        return None
    task, goal, checks = args[index + 3::2]
    if not SLUG.fullmatch(task) or not goal.strip() or not checks.strip() or max(len(goal), len(checks)) > 2000:
        return None
    return dict(task=task, goal=goal, checks=checks)


def safe_read(tool, data):
    if not isinstance(data, dict):
        return False
    if tool in READ_TOOLS:
        return True
    if tool not in SHELL_FIELDS:
        return False
    args = shell_args(data.get(SHELL_FIELDS[tool]))
    if not args:
        return False
    if args in (["git", "status"], ["git", "status", "--short"], ["git", "diff", "--check"],
                ["git", "rev-parse", "--show-toplevel"]):
        return True
    if args[0] in ("Get-Content", "cat", "Get-ChildItem", "ls"):
        values = [a for a in args[1:] if a not in ("-Raw", "-LiteralPath", "-Path")]
        return len(values) == 1 and not values[0].startswith(("-", "@")) and not any(
            c in values[0] for c in "*?[]")
    if args[0] == "rg" and 2 <= len(args) <= 5:
        return all(a in ("-n", "-i", "-F", "--fixed-strings") or not a.startswith(("-", "@"))
                   for a in args[1:])
    return False


def heartbeat_tool(tool):
    return isinstance(tool, str) and (tool in ("read_thread", "send_message_to_thread")
        or tool.startswith("mcp__") and tool.endswith(("__read_thread", "__send_message_to_thread")))


def agents_refresh(payload, turn):
    """Codex can refresh workspace guidance before dispatching a handoff."""
    meta = payload.get("internal_chat_message_metadata_passthrough")
    content = payload.get("content")
    if not (payload.get("type") == "message" and payload.get("role") == "user"
            and isinstance(meta, dict) and meta.get("turn_id") == turn
            and meta.get("content_item_kinds") == ["agents_md.instructions"]
            and isinstance(content, list) and len(content) == 1
            and isinstance(content[0], dict) and content[0].get("type") == "input_text"):
        return False
    items = meta.get("content_item_metadata")
    return (isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict)
            and items[0].get("provenance") == {"type": "agents_md"})


def current_delegation(event, cwd):
    """Check host lifecycle evidence only on a mismatched root turn."""
    raw = event.get("transcript_path")
    if not isinstance(raw, str) or not Path(raw).is_absolute():
        return False
    try:
        with Path(raw).open("rb") as stream:
            meta = json.loads(stream.readline(512 * 1024))
            if meta["type"] != "session_meta" or meta["payload"]["id"] != event["session_id"]:
                return False
            # Long-running sessions can be huge. Drop a partial leading line.
            offset = max(stream.tell(), stream.seek(0, os.SEEK_END) - 2 * 1024 * 1024)
            stream.seek(offset - 1)
            stream.readline(2 * 1024 * 1024)
            tail = stream.read(2 * 1024 * 1024 + 1)
        if len(tail) > 2 * 1024 * 1024 or not tail.endswith(b"\n"):
            return False
        phase = 0
        for line in tail.splitlines():
            row = json.loads(line)
            kind, payload = row["type"], row["payload"]
            if not isinstance(payload, dict):
                return False
            tag = payload.get("type")
            if kind == "event_msg" and tag == "task_started":
                phase = int(payload.get("turn_id") == event["turn_id"])
            elif kind == "event_msg" and tag in ("task_complete", "turn_aborted", "user_message"):
                phase = 0
            elif kind == "turn_context":
                phase = 2 if (phase == 1 and payload.get("turn_id") == event["turn_id"]
                              and Path(payload["cwd"]) == Path(cwd)) else 0
            elif kind == "response_item" and phase == 2:
                # Guidance alone never establishes a delegation.
                if agents_refresh(payload, event["turn_id"]):
                    continue
                if (tag != "function_call_output" or payload.get("namespace") != "codex_app"
                        or payload.get("name") != "send_message_to_thread"):
                    return False
                match = re.fullmatch(
                    r"<codex_delegation>\s*<source_thread_id>([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})"
                    r"</source_thread_id>\s*<input>(.*?)</input>\s*</codex_delegation>",
                    payload["output"], re.S)
                if not match or match[1] == event["session_id"] or not match[2].strip() or (
                        match[2].lstrip().startswith("AMP Watch v1")):
                    return False
                phase = 3
            elif kind == "response_item" and payload.get("role") == "user":
                phase = 0
        return phase == 3
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return False


def handle(event):
    kind = event.get("hook_event_name")
    session = ident(event.get("session_id"))
    cwd_raw = event.get("cwd")
    if not session or not isinstance(cwd_raw, str) or not Path(cwd_raw).is_absolute():
        return deny("Missing trusted session or working directory") if kind == "PreToolUse" else {}
    cwd = str(Path(cwd_raw).resolve())
    agent_raw = event.get("agent_id")
    agent = ident(agent_raw)
    if agent_raw and not agent:
        return deny("Invalid agent identity") if kind == "PreToolUse" else {}
    with locked(session) as (path, state):
        if kind == "SessionStart":
            if state is None and event.get("source") in ("startup", "resume", "clear", "fork", "compact"):
                save(path, fresh(session, cwd))
            elif state and state.get("cwd") == cwd and event.get("source") in ("startup", "clear", "fork"):
                state["generation"] += 1
                state["records"]["root"].update(generation=state["generation"], plan=None, tool_turn=None)
                state["pending"] = {}
                state["mode"] = "work"
                state["prompt_hash"] = None
                save(path, state)
            elif state and state.get("cwd") == cwd and event.get("source") in ("resume", "compact"):
                for record in state["records"].values():
                    record["tool_turn"] = None
                save(path, state)
            if state and state.get("mode") == "watch":
                return {}
            return context(kind, guidance())
        if state is None:
            if kind == "UserPromptSubmit":
                state = fresh(session, cwd)
            else:
                return deny("No trusted session record. Resume with lifecycle hooks enabled.") if kind == "PreToolUse" else {}
        if state.get("session") != session or state.get("cwd") != cwd or state.get("version") != 1:
            return deny("Session identity or workspace changed") if kind == "PreToolUse" else {}
        records = state["records"]
        if kind == "UserPromptSubmit":
            if agent:
                return context(kind, guidance())
            prompt = event.get("prompt")
            if not isinstance(prompt, str) or not prompt.strip():
                state["generation"] += 1
                records["root"].update(plan=None, tool_turn=None, generation=state["generation"])
                state["mode"] = "work"
                state["prompt_hash"] = None
            else:
                digest = hashlib.sha256(prompt.encode()).hexdigest()
                resume = prompt.strip().lower() in ("resume", "continue", "resume work", "continue work")
                if digest != state["prompt_hash"] and not resume:
                    state["generation"] += 1
                    records["root"].update(plan=None, tool_turn=None, generation=state["generation"])
                    state["pending"] = {}
                    state["mode"] = "watch" if prompt.lstrip().startswith("AMP Watch v1") else "work"
                    state["prompt_hash"] = digest
                else:
                    for record in records.values():
                        record["tool_turn"] = None
            save(path, state)
            return {} if state["mode"] == "watch" else context(kind, guidance())
        if kind == "SubagentStart":
            if state["mode"] == "watch":
                return context(kind, "AMP Watch is thread-only. Do not delegate during a heartbeat.")
            if agent and agent not in records:
                parent_id = ident(event.get("parent_tool_use_id"))
                pending = state["pending"]
                if parent_id:
                    parent = pending.pop(parent_id, None)
                elif len(pending) == 1:
                    key = next(iter(pending))
                    parent = pending.pop(key)
                else:
                    # Codex may start a subagent without a spawn PreToolUse.
                    # The shared session identifies the root grant in that case.
                    parent = "root" if not pending else None
                if parent in records and records[parent].get("plan") and records[parent]["generation"] == state["generation"]:
                    records[agent] = dict(parent=parent, generation=state["generation"], plan=None, tool_turn=None)
                    save(path, state)
            elif agent and agent in records:
                record = records[agent]
                parent = records.get(record["parent"])
                if parent and parent.get("plan") and parent["generation"] == state["generation"]:
                    if record["generation"] != state["generation"]:
                        record.update(generation=state["generation"], plan=None)
                    record["tool_turn"] = None
                    save(path, state)
            if not agent or agent not in records:
                return context(kind, "Child identity could not be linked to a current parent assignment. Ask the parent.")
            return context(kind, guidance() + " Follow the parent assignment and its existing grant.")
        if kind != "PreToolUse":
            return {}
        tool, data = event.get("tool_name"), event.get("tool_input")
        record = records.get(agent or "root")
        command = data.get(SHELL_FIELDS[tool]) if tool in SHELL_FIELDS and isinstance(data, dict) else None
        plan = plan_declaration(command)
        # A worker resumed after hook installation may have missed SubagentStart.
        # Only an explicit plan matching the current parent can rejoin the task.
        if (agent and agent != "root" and plan and state["mode"] == "work"
                and ident(event.get("turn_id")) and not event.get("parent_tool_use_id")
                and not state["pending"] and (not record or record["generation"] != state["generation"]
                                             or record["tool_turn"] not in (None, event["turn_id"]))):
            parent_key = record["parent"] if record else "root"
            parent = records.get(parent_key)
            if (parent and parent["generation"] == state["generation"] and parent.get("plan")
                    and parent["plan"]["task"] == plan["task"]):
                record = records[agent] = dict(parent=parent_key, generation=state["generation"],
                                               plan=plan, tool_turn=event["turn_id"])
        if not record or record["generation"] != state["generation"] or not ident(event.get("turn_id")):
            return deny("No current trusted thread record. Request a linked assignment or resume the session.")
        if state["mode"] == "watch":
            return {} if not agent and heartbeat_tool(tool) else deny("AMP Watch permits only authorized thread reads and sends.")
        turn = event["turn_id"]
        if record["tool_turn"] is None:
            record["tool_turn"] = turn
            save(path, state)
        elif record["tool_turn"] != turn:
            if not (not agent and not event.get("parent_tool_use_id")
                    and state["mode"] == "work" and current_delegation(event, cwd)):
                return deny("Stale tool turn. Resume or submit the current user instruction.")
            # Codex can deliver a cross-thread instruction without UserPromptSubmit.
            state["generation"] += 1
            state["pending"] = {}
            state["prompt_hash"] = None
            record.update(generation=state["generation"], tool_turn=turn, plan=None)
            save(path, state)
        if plan:
            record["plan"] = plan
            save(path, state)
            return context(kind, "AMP task declaration recorded. Follow AMP and host permissions.")
        if record["plan"] or safe_read(tool, data):
            if isinstance(tool, str) and (tool.endswith("spawn_agent") or tool == "Task"):
                key = ident(event.get("tool_use_id"))
                if key and record["plan"]:
                    state["pending"][key] = agent or "root"
                    save(path, state)
            return {}
        # Setup is advisory inside an identified work turn. Leave the host's
        # decision untouched and never synthesize a plan or a child assignment.
        key = [state["generation"], turn]
        if record.get("warned") == key:
            return {}
        record["warned"] = key
        save(path, state)
        return context(kind, "AMP plan missing. Check what already ran before retrying. " + guidance())


def main():
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser()
        parser.add_argument("action", choices=["plan"])
        parser.add_argument("--task", required=True)
        parser.add_argument("--goal", required=True)
        parser.add_argument("--checks", required=True)
        args = parser.parse_args()
        if not SLUG.fullmatch(args.task) or not args.goal.strip() or not args.checks.strip():
            parser.error("A task slug, goal and checks are required")
        print("AMP declaration submitted to the Codex PreToolUse guard.")
        return
    event = None
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict):
            raise ValueError("Expected a hook event object")
        result = handle(event)
    except (ValueError, OSError, TypeError, KeyError) as error:
        result = deny("Thread guard could not verify state: " + str(error)) if (
            isinstance(event, dict) and event.get("hook_event_name") == "PreToolUse") else {}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
