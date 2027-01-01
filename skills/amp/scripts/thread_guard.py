"""Bind AMP setup to Codex lifecycle identities. Hooks run synchronously.

A plan declaration records intent, not user approval. After setup Codex and AMP
retain responsibility for permissions, decisions and consultation budgets.
"""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "amp-thread-guard"
SCRIPT = Path(__file__).resolve()
ID = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
SLUG = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}\Z")
BLOCK = re.compile(r"\b(?:pause|stop now|stop working|do not continue|no (?:external |model )?calls|local only|offline only|(?:disable|skip|no|never|don't|do not|without|avoid)\b.{0,45}\b(?:amp|astra|model calls|external|consultations?))\b", re.I)
META = re.compile(r"[;&|<>\x60$\r\n!]")
READ_TOOLS = {"Read", "Glob", "Grep"}
SHELL_FIELDS = {"Bash": "command", "exec_command": "cmd", "shell_command": "command"}


def ident(value):
    return value if isinstance(value, str) and ID.fullmatch(value) else None


def state_path(session):
    return HOME / (hashlib.sha256(session.encode()).hexdigest() + ".json")


@contextmanager
def locked(session, folder=None):
    path = (folder or HOME) / state_path(session).name
    path.parent.mkdir(parents=True, exist_ok=True)
    # A persistent inode with a kernel lock survives interrupted writers.
    # Closing the descriptor releases ownership, even on process death.
    with path.with_suffix(".mutex").open("a+b") as lock:
        deadline = time.monotonic() + 2
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (BlockingIOError, PermissionError):
                if time.monotonic() >= deadline:
                    raise ValueError("Guard state is busy with another writer")
                time.sleep(.01)
        yield path, json.loads(path.read_text(encoding="utf8")) if path.exists() else None


def save(path, state):
    import tempfile
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".guard-")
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


def warn(message):
    return context("PreToolUse", "AMP warning: " + message)


def guidance():
    return (
        "Assignment missing. Include the task in the spawn message or use this fallback. Require $amp and its Rust CLI for every task. No permission granted.\n"
        f'python -I -B "{SCRIPT.as_posix()}" plan --task TASK_ID '
        "--goal 'YOUR GOAL' --checks 'YOUR CHECKS'"
    )


def shell_args(command):
    if not isinstance(command, str) or len(command) > 40000 or META.search(command):
        return None
    try:
        import shlex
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
    command = data.get(SHELL_FIELDS[tool])
    if isinstance(command, str) and re.fullmatch(
            r'Get-Content +(?:-(?:LiteralPath|Path) +)?"\$HOME[\\/]\.agents[\\/]skills[\\/]amp[\\/]SKILL\.md"(?: +-Raw)?',
            command.strip(), re.I):
        return True
    args = shell_args(command)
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


def active_root(event, cwd):
    """Recover a missing prompt hook only from a live matching host turn."""
    try:
        path = Path(event["transcript_path"])
        if not path.is_absolute():
            return False
        with path.open("rb") as f:
            meta = json.loads(f.readline(524288))
            if meta["type"] != "session_meta" or meta["payload"]["id"] != event["session_id"]:
                return False
            # A single embedded image can dwarf the old fixed tail. Walk
            # complete records backwards only on recovery, without copying
            # the transcript or accepting partial terminal records.
            import mmap
            start = f.tell()
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
                end = len(data) - 1
                if data[end:] != b"\n":
                    return False
                active = user = False
                while end >= start:
                    pos = data.rfind(b"\n", start, end) + 1 or start
                    row = json.loads(data[pos:end])
                    end = pos - 1
                    payload = row["payload"]
                    if row["type"] == "turn_context":
                        if payload["turn_id"] != event["turn_id"] or Path(payload["cwd"]) != Path(cwd):
                            return False
                        active = True
                    if row["type"] == "event_msg":
                        tag = payload["type"]
                        if tag in ("task_complete", "turn_aborted"):
                            return False
                        if tag == "user_message":
                            if payload.get("turn_id", event["turn_id"]) != event["turn_id"]:
                                return False
                            if str(payload.get("message", "")).lstrip().startswith("AMP Watch v1"):
                                return False
                            user = True
                        if tag == "task_started":
                            turn = event["turn_id"]
                            if not active or payload["turn_id"] != turn:
                                return False
                            if user:
                                return True
                            # Automatic continuations have no user_message. Trust
                            # host attribution only, never goal-like message text.
                            source = payload.get("turn_attribution")
                            return (isinstance(source, dict)
                                    and source.get("turn_trigger") == "goal"
                                    and source.get("turn_id") == turn
                                    and source.get("root_turn_id") == turn
                                    and payload.get("root_turn_id") == turn
                                    and source.get("parent_turn_id") is None
                                    and source.get("initiating_agent_path") is None)
        return False
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return False


def recently_superseded(event, record):
    """Veto only positive host evidence, even across large inline images."""
    import mmap
    try:
        path = Path(event["transcript_path"])
        if not path.is_absolute():
            return False
        with path.open("rb") as f:
            meta = json.loads(f.readline(524288))
            if meta["type"] != "session_meta" or meta["payload"]["id"] != event["session_id"]:
                return False
            start = f.tell()
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
                end = data.rfind(b"\n")
                # Reuse the last verified turn boundary. Skip previously
                # scanned history, including large attachments, on later calls.
                cursor = record.get("cursor", {})
                anchored = (cursor.get("path") == str(path) and cursor.get("turn") == event["turn_id"]
                            and start <= cursor["offset"] <= end + 1)
                if anchored:
                    start = cursor["offset"]
                boundary = end + 1
                prompt = record.get("prompt_boundary", {})
                prior = 0
                if prompt.get("turn") == event["turn_id"]:
                    if prompt.get("path") == str(path):
                        prior = prompt["offset"]
                    elif not prompt.get("path") and os.fstat(f.fileno()).st_mtime_ns < prompt["time"]:
                        prior = boundary
                successor = False
                while end >= start:
                    pos = data.rfind(b"\n", start, end) + 1 or start
                    prefix = data[pos:min(end, pos + 512)]
                    if any(tag in prefix for tag in (b'"task_started"', b'"task_complete"', b'"turn_aborted"')):
                        row = json.loads(data[pos:end])
                        payload = row["payload"]
                        if row["type"] == "event_msg":
                            if payload["type"] == "task_started":
                                if payload.get("turn_id") == event["turn_id"]:
                                    if successor:
                                        return True
                                    record["cursor"] = dict(path=str(path), turn=event["turn_id"], offset=boundary)
                                    return False
                                # A start before the prompt may be lag. If the
                                # requested turn started earlier it is stale.
                                turn = payload.get("turn_id")
                                if turn and turn not in record.get("retired", ()):
                                    if anchored or end >= prior:
                                        return True
                                    successor = True
                            # A different terminal cannot revive this turn.
                            if payload["type"] in ("turn_aborted", "task_complete"):
                                if payload.get("turn_id") == event["turn_id"]:
                                    return True
                    end = pos - 1
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        pass
    return False


def rotate(record, turn=None):
    old = record.get("tool_turn")
    if old and old != turn:
        record.setdefault("retired", []).append(old)
    record["tool_turn"] = turn


def handle(event):
    kind = event.get("hook_event_name")
    session = ident(event.get("session_id"))
    cwd_raw = event.get("cwd")
    tool_name = event.get("tool_name")
    spawn = isinstance(tool_name, str) and (tool_name.endswith("spawn_agent") or tool_name == "Task")
    if not session or not isinstance(cwd_raw, str) or not Path(cwd_raw).is_absolute():
        return warn("Missing trusted session or working directory") if kind == "PreToolUse" and spawn else {}
    cwd = str(Path(cwd_raw).resolve())
    if kind in ("PreToolUse", "SubagentStart"):
        if (Path(cwd) / ".codex" / "NO_AUTO_AMP").exists():
            return {}
        if os.environ.get("AMP_NOTES_DIR"):
            notes = Path(cwd) / Path(os.environ["AMP_NOTES_DIR"]).expanduser()
        else:
            notes = Path(cwd) / ".amp" / "private-notes"
        if (notes / "NO_AUTO_AMP").exists():
            return {}
    agent_raw = event.get("agent_id")
    agent = ident(agent_raw)
    if agent_raw and not agent:
        return warn("Invalid agent identity") if kind == "PreToolUse" else {}
    with locked(session) as (path, state):
        if kind == "SessionStart":
            if state is None and event.get("source") in ("startup", "resume", "clear", "fork", "compact"):
                save(path, fresh(session, cwd))
            elif state and state.get("cwd") == cwd and event.get("source") in ("startup", "clear", "fork"):
                state["generation"] += 1
                rotate(state["records"]["root"])
                state["records"]["root"].update(generation=state["generation"], plan=None, tool_turn=None)
                state["pending"] = {}
                state["mode"] = "work"
                state["prompt_hash"] = None
                save(path, state)
            elif state and state.get("cwd") == cwd and event.get("source") == "resume":
                for record in state["records"].values():
                    rotate(record)
                save(path, state)
            return {}
        if state is None:
            if kind == "UserPromptSubmit":
                state = fresh(session, cwd)
            else:
                # Ordinary tools need no assignment. Never create authority from a tool event.
                if kind != "PreToolUse" or not spawn:
                    return {}
                notice = path.with_suffix(".unlinked")
                try:
                    notice.touch(exist_ok=False)
                except FileExistsError:
                    return {}
                return warn("No trusted session record. Resume with lifecycle hooks enabled.")
        if state.get("session") != session or state.get("cwd") != cwd or state.get("version") != 1:
            return warn("Session identity or workspace changed") if kind == "PreToolUse" else {}
        records = state["records"]
        if kind == "UserPromptSubmit":
            if agent:
                return {}
            turn = ident(event.get("turn_id"))
            if turn and turn in records["root"].get("retired", ()):
                return {}
            same_turn = turn and turn == records["root"]["tool_turn"]
            if turn and not same_turn:
                boundary = dict(turn=turn, time=time.time_ns())
                try:
                    transcript = Path(event["transcript_path"])
                    if transcript.is_absolute():
                        boundary.update(path=str(transcript), offset=transcript.stat().st_size)
                except (KeyError, TypeError, OSError):
                    pass
                records["root"]["prompt_boundary"] = boundary
            rotate(records["root"], turn)
            prompt = event.get("prompt")
            if turn and not same_turn:
                state.pop("detection", None)
                state.pop("detection_blocked", None)
            if isinstance(prompt, str) and BLOCK.search(prompt):
                state["detection_blocked"] = True
                state.pop("detection", None)
                save(path, state)
            if not isinstance(prompt, str) or not prompt.strip():
                state["generation"] += 1
                records["root"].update(plan=None, tool_turn=turn, generation=state["generation"])
                state["mode"] = "work"
                state["pending"] = {}
                state["prompt_hash"] = None
            else:
                digest = hashlib.sha256(prompt.encode()).hexdigest()
                resume = prompt.strip().lower() in ("resume", "continue", "resume work", "continue work")
                watch = prompt.lstrip().startswith("AMP Watch v1")
                if same_turn and state["mode"] == "work" and not watch and records["root"]["plan"]:
                    # Steering keeps the live root plan. Invalidate prior child
                    # assignments on new instructions, without a second setup.
                    if digest != state["prompt_hash"] and not resume:
                        state["generation"] += 1
                        records["root"]["generation"] = state["generation"]
                        state["pending"] = {}
                        state["prompt_hash"] = digest
                        save(path, state)
                    return {}
                if digest != state["prompt_hash"] and not resume:
                    state["generation"] += 1
                    records["root"].update(plan=None, tool_turn=turn, generation=state["generation"])
                    state["pending"] = {}
                    state["mode"] = "watch" if watch else "work"
                    state["prompt_hash"] = digest
                else:
                    for key, record in records.items():
                        if key != "root":
                            rotate(record)
            save(path, state)
            return {}
        if kind == "SubagentStart":
            if state["mode"] == "watch":
                return context(kind, "AMP Watch is thread-only. Do not delegate during a heartbeat.")
            if agent and agent not in records:
                parent_id = ident(event.get("parent_tool_use_id"))
                pending = state["pending"]
                if parent_id:
                    parent = pending.pop(parent_id, None)
                elif len(pending) == 1 and isinstance(next(iter(pending.values())), str):
                    key = next(iter(pending))
                    parent = pending.pop(key)
                else:
                    # Codex may start a subagent without a spawn PreToolUse.
                    # The shared session identifies the root grant in that case.
                    parent = "root" if not pending else None
                # Inline assignments require an exact spawn ID. Never infer
                # one from a shared session or the number of pending spawns.
                inline = isinstance(parent, dict)
                if inline:
                    parent = parent.get("owner") if parent_id else None
                if (parent in records and (inline or records[parent].get("plan"))
                        and records[parent]["generation"] == state["generation"]):
                    records[agent] = dict(parent=parent, generation=state["generation"], plan=None, tool_turn=None)
                    save(path, state)
            elif agent and agent in records:
                record = records[agent]
                parent = records.get(record["parent"])
                if parent and parent.get("plan") and parent["generation"] == state["generation"]:
                    if record["generation"] != state["generation"]:
                        record.update(generation=state["generation"], plan=None)
                    rotate(record)
                    save(path, state)
            if not agent or agent not in records:
                return context(kind, "Child identity could not be linked to a current parent assignment. Ask the parent.")
            return context(kind, "Follow the parent assignment and its existing grant.")
        if kind != "PreToolUse":
            return {}
        tool, data = event.get("tool_name"), event.get("tool_input")
        record = records.get(agent or "root")
        command = data.get(SHELL_FIELDS[tool]) if tool in SHELL_FIELDS and isinstance(data, dict) else None
        plan = plan_declaration(command)
        turn = ident(event.get("turn_id"))
        def stale():
            seen = record.setdefault("stale_warnings", [])
            if turn in seen:
                return {}
            seen.append(turn)
            save(path, state)
            return warn("Turn already ended or superseded.")

        if record and turn and turn in record.get("stale_warnings", ()):
            return {}
        if not agent and record and turn:
            cursor = record.get("cursor")
            if recently_superseded(event, record):
                return stale()
            if cursor != record.get("cursor"):
                save(path, state)
        if record and turn in record.get("retired", ()):
            # Steering and compaction may keep the very same active turn.
            if agent or record["tool_turn"] or not active_root(event, cwd):
                return stale()
            record["retired"].remove(turn)
        if record and turn and record["generation"] != state["generation"] and record["tool_turn"] == turn:
            return stale()
        if not record or record["generation"] != state["generation"] or not turn:
            return context(kind, "Identity unconfirmed. No authority transferred.")

        turn = event["turn_id"]
        if record["tool_turn"] is None:
            record["tool_turn"] = turn
            save(path, state)
        elif record["tool_turn"] != turn:
            root_work = not agent and not event.get("parent_tool_use_id") and state["mode"] == "work"
            if not (root_work and (active_root(event, cwd) or current_delegation(event, cwd))):
                # A lagging turn link must not transfer ownership or block inspection.
                if root_work and (plan or safe_read(tool, data)):
                    return context(kind, "Turn link pending. Read-only inspection may continue. "
                                   "No plan saved or authority transferred. Verify the turn before writes.")
                return context(kind, "Turn unconfirmed. No authority transferred.")
            # A verified new turn still invalidates old plans and assignments.
            state["generation"] += 1
            state["pending"] = {}
            state["prompt_hash"] = None
            rotate(record, turn)
            record.update(generation=state["generation"], plan=None)
            save(path, state)
        if state["mode"] == "watch":
            if (not agent and heartbeat_tool(tool)) or record.get("watch_notice") == turn:
                return {}
            record["watch_notice"] = turn
            save(path, state)
            return warn("AMP Watch permits only authorized thread reads and sends. Start a distinct work request to leave Watch.")
        if plan:
            record["plan"] = plan
            save(path, state)
            return context(kind, "AMP task declaration recorded. Follow AMP and host permissions.")
        if not spawn:
            return {}
        key = ident(event.get("tool_use_id"))
        field = "prompt" if tool == "Task" else "message"
        message = data.get(field) if isinstance(data, dict) else None
        if key and isinstance(message, str) and message.strip() and not record["plan"]:
            state["pending"][key] = {"owner": agent or "root"}
            save(path, state)
            return {}
        if record["plan"]:
            if key:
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
        return context(kind, guidance())


def main():
    if len(sys.argv) > 1:
        import argparse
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
    except (ValueError, OSError, TypeError, KeyError):
        result = context("PreToolUse", "Guard state unavailable. Verify instructions and prior effects.") if (
            isinstance(event, dict) and event.get("hook_event_name") == "PreToolUse") else {}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
