"""Synthetic lifecycle tests. No real hook records touched."""
import importlib.util
import sys
import tempfile
from pathlib import Path

src = Path(sys.argv[1]) if len(sys.argv)>1 else Path('skills/amp/scripts/thread_guard.py')
spec = importlib.util.spec_from_file_location("guard",src)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
with tempfile.TemporaryDirectory() as tmp:
    g.HOME = Path(tmp)
    def call(turn, kind="PreToolUse", **kw):
        event = dict(session_id="fixture", cwd=tmp, turn_id=turn, hook_event_name=kind,
                     tool_name="Edit", tool_input={})
        event.update(kw)
        result = g.handle(event)
        output = result.get("hookSpecificOutput", {})
        assert "permissionDecision" not in output and "decision" not in result
        return not output.get("additionalContext", "").startswith("AMP warning:")

    # A copied template must never register an unrelated assignment.
    assert g.plan_declaration(g.guidance().splitlines()[-1]) is None
    plan = dict(tool_name="exec_command", tool_input=dict(cmd=f'python "{g.SCRIPT.as_posix()}" plan --task sample --goal goal --checks tests'))
    call("a","UserPromptSubmit",prompt="task")
    assert call("a",**plan)
    call("a", "UserPromptSubmit", prompt="keep testing light")
    call(None, "SessionStart", source="compact")
    assert call("a")
    assert __import__("json").loads(g.state_path("fixture").read_text())["records"]["root"]["plan"]
    call("w1","SubagentStart",agent_id="worker")
    assert call("w1",agent_id="worker",**plan)
    call("b","UserPromptSubmit",prompt="new")
    assert not call("a"), "old turn reclaimed prompt reset"
    assert call("unknown"), "unlinked turn beat prompt"
    before = g.state_path("fixture").read_bytes()
    read_only = dict(tool_name="exec_command", tool_input=dict(cmd="Get-Content README.md"))
    assert call("unknown", **plan) and call("unknown", **read_only)
    assert call("unknown", tool_name="exec_command", tool_input=dict(cmd="Get-Content README.md; other"))
    assert call("unknown", parent_tool_use_id="nested", **read_only)
    assert call("a", **read_only)
    assert call("unknown")
    assert g.state_path("fixture").read_bytes() == before
    assert call("b",**plan)
    assert not call("w1",agent_id="worker",**plan)
    call("w2","SubagentStart",agent_id="worker")
    assert call("w2",agent_id="worker",**plan)
    assert call("w1",agent_id="worker",**plan)
    assert call("w3",agent_id="worker",**plan)
    call("c","UserPromptSubmit",prompt="continue")
    assert not call("b")
    assert call("c")
    call(None,"SessionStart",source="resume")
    assert not call("c")
    assert call("d")
    call(None,"UserPromptSubmit",prompt="new again")
    assert not call("d")
    assert call("e")
    call("f","UserPromptSubmit",prompt="AMP Watch v1 test")
    assert not call("e",tool_name="mcp__codex_app__read_thread")
    assert call("f",tool_name="mcp__codex_app__read_thread")
    assert not call("f")
    print("PASS stale root, child, resume, watch and active controls")
    import json
    log = Path(tmp)/"host.jsonl"
    def entry(kind, **payload):
        with log.open("a",encoding="utf8") as f:
            f.write(json.dumps(dict(type=kind,payload=payload))+"\n")
    entry("session_meta", id="fixture")
    call("g","UserPromptSubmit",prompt="working")
    assert call("g",**plan)
    entry("event_msg", type="task_started", turn_id="h")
    entry("turn_context", turn_id="h", cwd=tmp)
    entry("event_msg", type="user_message", images=["x" * 3000000])
    assert not call("g", transcript_path=str(log)), "missed prompt allowed superseded task"
    assert call("h", transcript_path=str(log), **plan), "current plan blocked without UserPromptSubmit"
    assert call("g", transcript_path=str(log), **plan)
    entry("event_msg", type="task_complete", turn_id="h")
    assert not call("h", transcript_path=str(log)), "completed turn still active"
    entry("event_msg", type="task_started", turn_id="i")
    entry("turn_context", turn_id="i", cwd=tmp)
    entry("event_msg", type="turn_aborted", turn_id="i")
    assert not call("i", transcript_path=str(log), **plan)
    print("PASS live declaration without prompt hook and aborted control")
    entry("event_msg", type="task_started", turn_id="j")
    call("j","UserPromptSubmit",prompt="new job")
    assert call("j", transcript_path=str(log), **plan)
    call("k","UserPromptSubmit",prompt="next job")
    assert call("k", transcript_path=str(log), **plan), "transcript lag blocked current prompt"
    assert not call("j", transcript_path=str(log), **plan)
    print("PASS fresh prompt ahead of transcript and retired control")

    def goal(turn, cwd=tmp, **extra):
        source = dict(turn_id=turn, root_turn_id=turn, turn_trigger="goal")
        source.update(extra)
        entry("event_msg", type="task_started", turn_id=turn,
              root_turn_id=turn, turn_attribution=source)
        entry("turn_context", turn_id=turn, cwd=cwd)

    live = dict(transcript_path=str(log))
    goal("l")
    assert call("l", **live, tool_name="update_goal")
    assert call("l", **live, **plan)
    assert not call("k", **live, **plan)
    entry("event_msg", type="turn_aborted", turn_id="l")
    assert not call("l", **live)
    goal("m", parent_turn_id="l")
    assert call("m", **live)
    goal("n", cwd=str(Path(tmp) / "elsewhere"))
    assert call("n", **live)
    entry("event_msg", type="task_started", turn_id="o")
    entry("turn_context", turn_id="o", cwd=tmp)
    entry("event_msg", type="agent_message", message="goal")
    assert call("o", **live)
    goal("p")
    assert call("p", **live)
    goal("q")
    entry("event_msg", type="task_complete", turn_id="q")
    assert not call("p", **live), "missed completed successor revived stale turn"
    assert not call("q", **live)
    print("PASS automatic goals, attribution, workspace, abort and completed successor")

    call("r", "UserPromptSubmit", prompt="fresh", **live)
    entry("event_msg", type="task_started", turn_id="r")
    entry("event_msg", type="task_started", turn_id="s")
    entry("event_msg", type="task_complete", turn_id="s")
    assert not call("r", **live), "first check missed completed successor"
    entry("event_msg", type="task_started", turn_id="unknown")
    call("t", "UserPromptSubmit", prompt="new", **live)
    assert call("t", **live, **plan), "lagging transcript blocked fresh prompt"
    assert call("r", **live)
    entry("event_msg", type="task_started", turn_id="t")
    assert call("t", **live)
    entry("event_msg", type="turn_aborted", turn_id="t")
    assert not call("t", **live)
    read = 'Get-Content "$HOME/.agents/skills/amp/SKILL.md" -Raw'
    assert g.safe_read("exec_command", dict(cmd=read))
    assert not g.safe_read("exec_command", dict(cmd=read + "; other"))
    print("PASS first check, lagging transcript, abort and exact setup read")

    import subprocess
    g.state_path("fixture").with_suffix(".lock").touch()
    child = """import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import thread_guard as g
g.HOME = Path(sys.argv[2])
with g.locked('fixture'):
    print('locked', flush=True)
    input()
    os._exit(0)
"""
    with subprocess.Popen([sys.executable, "-B", "-c", child, str(src.parent), tmp],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as owner:
        assert owner.stdout.readline().strip() == "locked"
        from unittest.mock import patch
        with patch.object(g.time, "monotonic", side_effect=[0, 3]):
            try:
                with g.locked("fixture"):
                    raise AssertionError("concurrent lock admitted")
            except ValueError as exc:
                assert "busy" in str(exc)
        owner.communicate("\n", timeout=5)
        assert owner.returncode == 0
    with g.locked("fixture") as (_, state):
        assert state["session"] == "fixture"
    print("PASS concurrent writer exclusion and abrupt release")

    import io, json
    with patch.object(g, "handle", side_effect=OSError()), patch.object(sys, "argv", ["guard"]), \
            patch.object(sys, "stdin", io.StringIO('{"hook_event_name":"PreToolUse"}')), \
            patch.object(sys, "stdout", new_callable=io.StringIO) as out:
        g.main()
        result = json.loads(out.getvalue())["hookSpecificOutput"]
        assert "unavailable" in result["additionalContext"] and "permissionDecision" not in result
    print("PASS logging failure leaves authority unchanged")
