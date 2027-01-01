"""Offline lifecycle replay for either the working tree or an installed AMP."""
import json
from pathlib import Path
import sys
import tempfile

skill = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "skills/amp"
sys.path.insert(0, str(skill.resolve() / "scripts"))
import auto_amp as hook
import thread_guard as guard
import consult

assert hook.CONSULTATION_LIMIT == consult.CONSULTATION_LIMIT == 20
for module in (hook, consult):
    assert "SKILL.md" not in Path(module.__file__).read_text(encoding="utf8")


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root / "profile"
    guard.HOME = home / "amp-thread-guard"
    path = home / "sessions/rollout-fixture.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text("not read in detect mode")
    event = dict(session_id="fixture", cwd=str(root), turn_id="a", transcript_path=str(path))

    def call(kind="PreToolUse", **fields):
        return guard.handle(dict(event, hook_event_name=kind, **fields))

    def state():
        return json.loads(guard.state_path("fixture").read_bytes())

    def post(key, code=2, cmd="test private-canary", stamp=10):
        return hook.handle(dict(event, hook_event_name="PostToolUse", tool_name="exec_command",
                                tool_use_id=key, tool_input={"cmd": cmd}, tool_response={"exit_code": code}),
                           root, home, ask=None, now=lambda: stamp, live=False)

    assert not call(tool_name="Edit")
    assert call(tool_name="spawn_agent")
    assert not call(tool_name="spawn_agent")
    assert not guard.state_path("fixture").exists()
    disabled = root / ".codex/NO_AUTO_AMP"
    disabled.parent.mkdir()
    disabled.touch()
    assert not call("SubagentStart", agent_id="unassigned")
    disabled.unlink()
    assert not call("SessionStart", source="startup")
    assert not call("UserPromptSubmit", prompt="edit a line")
    assert not call(tool_name="Edit", tool_input={})
    assert state()["records"]["root"]["plan"] is None
    assert not post("1", 1, "rg missing")
    assert not post("2", 1, "rg missing")
    assert "detection" not in state()
    assert not post("3") and not post("3")
    assert "repeated failure" in post("4") and not post("5")
    assert not post("6", 0) and not post("7")
    assert not post("8", stamp=920)
    assert "private-canary" not in json.dumps(state())
    assert not (root / ".amp").exists()
    assert call(tool_name="spawn_agent", tool_use_id="unbound")
    call("SubagentStart", agent_id="orphan", parent_tool_use_id="unbound")
    assert "orphan" not in state()["records"] and not state()["pending"]
    assert not call(tool_name="spawn_agent", tool_use_id="inline", tool_input={"message": "private-canary"})
    assert "private-canary" not in json.dumps(state())
    call("SubagentStart", agent_id="unknown")
    call("SubagentStart", agent_id="other", parent_tool_use_id="wrong")
    assert set(state()["records"]) == {"root"}
    call("SubagentStart", agent_id="linked", parent_tool_use_id="inline")
    assert state()["records"]["linked"]["parent"] == "root"
    assert not state()["pending"] and state()["records"]["root"]["plan"] is None
    call("SubagentStart", agent_id="duplicate", parent_tool_use_id="inline")
    assert "duplicate" not in state()["records"]
    cmd = f'python -I -B "{guard.SCRIPT.as_posix()}" plan --task sample --goal goal --checks tests'
    call(tool_name="exec_command", tool_input={"cmd": cmd})
    assert not call(tool_name="spawn_agent", tool_use_id="bound")
    call("SubagentStart", agent_id="worker", parent_tool_use_id="bound")
    assert state()["records"]["worker"]["parent"] == "root"
    event["turn_id"] = "b"
    call("UserPromptSubmit", prompt="a different request")
    assert not post("9", stamp=921)
    assert "repeated failure" in post("10", stamp=922)
    assert not post("11", 2, "rg bad")
    assert post("12", 2, "rg bad")
    call("UserPromptSubmit", prompt="stop now")
    assert not post("13") and not post("14")
    assert not (root / ".amp").exists()

    marker = root / "consultation.01.once"
    marker.write_text("receipt")
    assert hook.next_slot(root, 20) is None
    receipt = root / "consultation.01-attempt.jsonl"
    data = dict(receipt_id="receipt", provider="codex", profile={"model": "model"}, served_model="model",
                dispatch_count=1, synthetic=False, outcome="completed")
    for change in ({"synthetic": True}, {"receipt_id": "other"}, {"served_model": "wrong"}):
        receipt.write_text(json.dumps(dict(data, **change)))
        assert hook.next_slot(root, 20) is None
    receipt.write_text(json.dumps(data))
    assert hook.next_slot(root, 20) == 2 and hook.next_slot(root, 1) is None
    print("PASS quiet startup, scoped detection, delegation, receipt accounting", skill)
