"""Deterministic Codex hook event tests; no live inference or host calls."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/amp/scripts/thread_guard.py"
spec = importlib.util.spec_from_file_location("thread_guard", SCRIPT)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cwd = Path(self.temp.name).resolve()
        guard.HOME = self.cwd / "state"
        self.base = dict(session_id="session-1", cwd=str(self.cwd))
        self.event("SessionStart", source="startup")
        self.event("UserPromptSubmit", turn_id="user-turn", prompt="Fix retry behavior")

    def event(self, kind, **fields):
        return guard.handle(dict(self.base, hook_event_name=kind, **fields))

    def tool(self, name, data, turn="tool-turn", **fields):
        return self.event("PreToolUse", turn_id=turn, tool_name=name, tool_input=data, **fields)

    def denied(self, result):
        self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")

    def command(self):
        return f'python -I -B "{SCRIPT.as_posix()}" plan --task retry --goal \'Fix retry\' --checks \'Retry passes\''

    def plan(self, **fields):
        result = self.tool("Bash", {"command": self.command()}, **fields)
        self.assertNotIn("permissionDecision", result.get("hookSpecificOutput", {}))

    def test_setup_and_host_permissions(self):
        self.denied(self.tool("apply_patch", {"command": "change"}))
        self.assertEqual(self.tool("Bash", {"command": "git status --short"}), {})
        self.denied(self.tool("Bash", {"command": self.command() + "; echo bypass"}))
        self.plan()
        self.assertEqual(self.tool("Bash", {"command": "anything the host permits"}), {})
        self.assertEqual(self.tool("apply_patch", {"command": "host handles this"}), {})
        self.denied(self.tool("Bash", {"command": "git status"}, turn="stale"))

    def test_shell_aliases_and_real_command(self):
        for name, field in (("exec_command", "cmd"), ("shell_command", "command")):
            self.assertIn("hookSpecificOutput", self.tool(name, {field: self.command()}))
        command = [sys.executable, "-I", "-B", str(SCRIPT), "plan", "--task", "retry",
                   "--goal", "Fix retry", "--checks", "Retry passes"]
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
        shell = ["powershell", "-NoProfile", "-Command"] if os.name == "nt" else ["sh", "-c"]
        result = subprocess.run([*shell, self.command()], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_stdin_event_dispatch(self):
        env = dict(os.environ, CODEX_HOME=str(self.cwd / "codex"))

        def invoke(kind, **fields):
            event = dict(self.base, hook_event_name=kind, **fields)
            result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT)],
                                    input=json.dumps(event), text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

        invoke("SessionStart", source="startup")
        invoke("UserPromptSubmit", turn_id="u1", prompt="Fix retry")
        self.denied(invoke("PreToolUse", turn_id="t1", tool_name="apply_patch",
                           tool_input={"command": "change"}))
        invoke("PreToolUse", turn_id="t1", tool_name="exec_command", tool_input={"cmd": self.command()})
        self.assertEqual(invoke("PreToolUse", turn_id="t1", tool_name="apply_patch",
                                tool_input={"command": "change"}), {})

    def test_linked_child_and_nested_followup(self):
        self.plan()
        self.tool("spawn_agent", {"message": "work"}, tool_use_id="spawn-1")
        self.event("SubagentStart", agent_id="child", turn_id="child-start",
                   parent_tool_use_id="spawn-1")
        self.denied(self.tool("Bash", {"command": "cargo test"}, agent_id="child", turn="child-turn"))
        self.plan(agent_id="child", turn="child-turn")
        self.tool("spawn_agent", {"message": "review"}, agent_id="child", turn="child-turn",
                  tool_use_id="spawn-2")
        self.event("SubagentStart", agent_id="nested", turn_id="nested-start",
                   parent_tool_use_id="spawn-2")
        self.plan(agent_id="nested", turn="nested-turn")
        self.event("SubagentStart", agent_id="child", turn_id="followup")
        self.assertEqual(self.tool("Bash", {"command": "cargo test"}, agent_id="child", turn="followup"), {})
        state = json.loads(guard.state_path("session-1").read_text())
        self.assertEqual(state["records"]["nested"]["parent"], "child")

    def test_root_fallback_and_unknown_child(self):
        self.plan()
        self.event("SubagentStart", agent_id="child", turn_id="start")
        self.plan(agent_id="child", turn="child-turn")
        self.denied(self.tool("Bash", {"command": "cargo test"}, agent_id="unknown"))

    def test_legacy_worker_rejoins_only_on_matching_parent_plan(self):
        child = dict(agent_id="legacy", turn="child-turn")
        cmd = {"command": self.command()}
        self.denied(self.tool("Bash", cmd, **child))
        self.plan()
        self.denied(self.tool("Bash", {"command": self.command().replace("retry", "other")}, **child))
        self.denied(self.tool("Bash", cmd, parent_tool_use_id="unknown", **child))
        self.plan(**child)
        self.assertEqual(self.tool("Bash", {"command": "cargo test"}, **child), {})
        child["turn"] = "followup"
        self.denied(self.tool("apply_patch", {}, **child))
        self.plan(**child)
        self.event("UserPromptSubmit", turn_id="new", prompt="New instructions")
        self.denied(self.tool("Bash", cmd, **child))
        self.plan(turn="new")
        self.plan(**child)
        state = json.loads(guard.state_path("session-1").read_text())
        self.assertEqual(state["records"]["legacy"]["parent"], "root")

    def test_resume_preserves_and_new_prompt_invalidates(self):
        self.plan()
        self.event("SessionStart", source="resume")
        self.event("UserPromptSubmit", turn_id="different-user-turn", prompt="continue")
        self.assertEqual(self.tool("Bash", {"command": "cargo test"}, turn="new-tool-turn"), {})
        self.event("UserPromptSubmit", turn_id="new-user-turn", prompt="Review another issue")
        self.denied(self.tool("Bash", {"command": "cargo test"}, turn="next-tool-turn"))
        self.plan(turn="next-tool-turn")

    def test_watch_is_thread_only(self):
        self.event("UserPromptSubmit", turn_id="watch", prompt="AMP Watch v1 | every 15 minutes")
        self.assertEqual(self.tool("mcp__codex__read_thread", {}, turn="watch"), {})
        self.assertEqual(self.tool("mcp__codex__send_message_to_thread", {}, turn="watch"), {})
        self.denied(self.tool("Bash", {"command": "git status"}, turn="watch"))
        self.denied(self.tool("spawn_agent", {}, turn="watch"))
        self.denied(self.tool("mcp__other__run", {}, turn="watch"))

    def test_missing_identity_and_workspace(self):
        result = guard.handle(dict(hook_event_name="PreToolUse", cwd=str(self.cwd)))
        self.denied(result)
        self.denied(guard.handle(dict(self.base, hook_event_name="PreToolUse", session_id="other",
                                      turn_id="t", tool_name="Bash", tool_input={"command": "pwd"})))


if __name__ == "__main__":
    unittest.main()
