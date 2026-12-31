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

    def warned(self, result):
        output = result["hookSpecificOutput"]
        self.assertNotIn("permissionDecision", output)
        self.assertIn("plan --task", output["additionalContext"])
        self.assertIn("once", output["additionalContext"])

    def command(self):
        return f'python -I -B "{SCRIPT.as_posix()}" plan --task retry --goal \'Fix retry\' --checks \'Retry passes\''

    def plan(self, **fields):
        result = self.tool("Bash", {"command": self.command()}, **fields)
        self.assertNotIn("permissionDecision", result.get("hookSpecificOutput", {}))

    def delegation_rows(self):
        envelope = ("<codex_delegation>\n  <source_thread_id>01a2caf4-8377-70d2-8872-283a7e6f9d42"
                    "</source_thread_id>\n  <input>Use AMP\nCheck sync</input>\n</codex_delegation>")
        return [
            dict(type="session_meta", payload=dict(id="session-1")),
            dict(type="event_msg", payload=dict(type="task_started", turn_id="next")),
            dict(type="turn_context", payload=dict(turn_id="next", cwd=str(self.cwd))),
            dict(type="response_item", payload=dict(type="function_call_output", namespace="codex_app",
                                                    name="send_message_to_thread", output=envelope)),
        ]

    def test_news_qa_handoff_after_agents_refresh(self):
        self.plan()
        path = self.cwd / "session.jsonl"
        rows = self.delegation_rows()
        meta = dict(turn_id="next", content_item_kinds=["agents_md.instructions"],
                    content_item_metadata=[dict(provenance=dict(type="agents_md"))])
        content = [dict(type="input_text", text="# AGENTS.md instructions")]
        refresh = dict(type="message", role="user", content=content,
                       internal_chat_message_metadata_passthrough=meta)

        def attempt(message, suffix):
            items = rows[:3] + [dict(type="response_item", payload=message),
                                dict(type="world_state", payload={})] + suffix
            path.write_text("".join(json.dumps(item) + "\n" for item in items), encoding="utf8")
            return self.tool("exec_command", {"cmd": self.command()}, turn="next",
                             transcript_path=str(path))

        self.denied(attempt(refresh, []))
        for bad in ({}, dict(meta, turn_id="old"), dict(meta, content_item_kinds=["user"]),
                    dict(meta, content_item_metadata=[dict(provenance=dict(type="user"))])):
            self.denied(attempt(dict(refresh, internal_chat_message_metadata_passthrough=bad), rows[3:]))
        self.denied(attempt(dict(refresh, content=content * 2), rows[3:]))
        self.denied(attempt(refresh, rows[3:] + [dict(type="response_item", payload=refresh)]))
        result = attempt(refresh, rows[3:])
        self.assertNotIn("permissionDecision", result["hookSpecificOutput"])
        self.assertIn("declaration recorded", result["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.tool("apply_patch", {}, turn="next"), {})
        self.denied(self.tool("apply_patch", {}, turn="tool-turn", transcript_path=str(path)))

    def test_delegated_turn_requires_current_host_evidence(self):
        self.plan()
        self.tool("spawn_agent", {}, tool_use_id="pending")
        state = guard.state_path(self.base["session_id"])
        before = state.read_bytes()
        path = self.cwd / "session.jsonl"
        rows = self.delegation_rows()
        envelope = rows[3]["payload"]["output"]

        def write(items):
            path.write_text("".join(json.dumps(row) + "\n" for row in items), encoding="utf8")

        def declare(**fields):
            return self.tool("exec_command", {"cmd": self.command()}, turn="next",
                             transcript_path=str(path), **fields)

        self.denied(declare())
        for index, fields in [(0, dict(id="other")), (1, dict(turn_id="old")),
                              (2, dict(cwd=str(self.cwd.parent))), (2, dict(turn_id="old")),
                              (3, dict(namespace="other")), (3, dict(output="<input>sync</input>")),
                              (3, dict(output=envelope.replace("Use AMP", "AMP Watch v1")))]:
            changed = rows.copy()
            changed[index] = dict(rows[index], payload=dict(rows[index]["payload"], **fields))
            write(changed)
            self.denied(declare())
        for kind in ("task_complete", "turn_aborted", "task_started", "user_message"):
            write(rows + [dict(type="event_msg", payload=dict(type=kind, turn_id="another"))])
            self.denied(declare())
        write(rows)
        self.denied(declare(parent_tool_use_id="pending"))
        self.denied(declare(agent_id="root"))
        self.denied(self.tool("apply_patch", {}, turn="next"))
        self.assertEqual(state.read_bytes(), before)
        self.plan(turn="next", transcript_path=str(path))
        after = json.loads(state.read_bytes())
        self.assertEqual(after["pending"], {})
        self.assertEqual(after["generation"], json.loads(before)["generation"] + 1)
        self.assertEqual(self.tool("apply_patch", {}, turn="next"), {})
        self.denied(self.tool("Bash", {"command": self.command()}, transcript_path=str(path)))
        self.plan(turn="next", transcript_path=str(path))
        self.assertEqual(json.loads(state.read_bytes()), after)
        for row in rows[1:3]:
            row["payload"]["turn_id"] = "third"
        write(rows)
        self.warned(self.tool("exec_command", {"cmd": "inventory"}, turn="third", transcript_path=str(path)))
        self.assertIsNone(json.loads(state.read_bytes())["records"]["root"]["plan"])
        self.assertEqual(self.tool("exec_command", {"cmd": "inventory"}, turn="third"), {})
        self.plan(turn="third", transcript_path=str(path))
        self.denied(declare())
        self.event("UserPromptSubmit", prompt="AMP Watch v1 scheduled")
        self.denied(declare())

    def test_setup_and_host_permissions(self):
        self.warned(self.tool("apply_patch", {"command": "change"}))
        self.assertEqual(self.tool("apply_patch", {"command": "change"}), {})
        self.assertEqual(self.tool("Bash", {"command": "git status --short"}), {})
        self.assertEqual(self.tool("Bash", {"command": self.command() + "; echo bypass"}), {})
        self.assertIsNone(json.loads(guard.state_path("session-1").read_bytes())["records"]["root"]["plan"])
        self.plan()
        self.assertEqual(self.tool("Bash", {"command": "anything the host permits"}), {})
        self.assertEqual(self.tool("apply_patch", {"command": "host handles this"}), {})
        self.denied(self.tool("Bash", {"command": "git status"}, turn="stale"))

    def test_warning_resets_on_new_assignment_without_creating_a_grant(self):
        self.assertEqual(self.tool("Bash", {"command": "git status"}), {})
        self.warned(self.tool("spawn_agent", {}, tool_use_id="unplanned"))
        self.assertEqual(json.loads(guard.state_path("session-1").read_bytes())["pending"], {})
        self.event("SubagentStart", agent_id="unlinked", parent_tool_use_id="unplanned")
        self.denied(self.tool("apply_patch", {}, agent_id="unlinked"))
        self.event("UserPromptSubmit", prompt="Next task")
        self.warned(self.tool("apply_patch", {}, turn="new"))
        self.plan(turn="new")
        self.assertEqual(self.tool("apply_patch", {}, turn="new"), {})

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
        self.warned(invoke("PreToolUse", turn_id="t1", tool_name="apply_patch",
                           tool_input={"command": "change"}))
        invoke("PreToolUse", turn_id="t1", tool_name="exec_command", tool_input={"cmd": self.command()})
        self.assertEqual(invoke("PreToolUse", turn_id="t1", tool_name="apply_patch",
                                tool_input={"command": "change"}), {})

    def test_linked_child_and_nested_followup(self):
        self.plan()
        self.tool("spawn_agent", {"message": "work"}, tool_use_id="spawn-1")
        self.event("SubagentStart", agent_id="child", turn_id="child-start",
                   parent_tool_use_id="spawn-1")
        self.warned(self.tool("Bash", {"command": "cargo test"}, agent_id="child", turn="child-turn"))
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
        self.warned(self.tool("Bash", {"command": "cargo test"}, turn="next-tool-turn"))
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
