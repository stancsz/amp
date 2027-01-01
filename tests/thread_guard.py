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
        self.event("UserPromptSubmit", turn_id="tool-turn", prompt="Fix retry behavior")

    def event(self, kind, **fields):
        return guard.handle(dict(self.base, hook_event_name=kind, **fields))

    def tool(self, name, data, turn="tool-turn", **fields):
        return self.event("PreToolUse", turn_id=turn, tool_name=name, tool_input=data, **fields)

    def advisory(self, result, message="authority transferred"):
        self.assertNotIn("decision", result)
        output = result["hookSpecificOutput"]
        self.assertNotIn("permissionDecision", output)
        self.assertIn(message, output["additionalContext"])

    def warned(self, result):
        output = result["hookSpecificOutput"]
        self.assertNotIn("permissionDecision", output)
        self.assertIn("Assignment missing", output["additionalContext"])
        self.assertIn("No permission granted", output["additionalContext"])

    def command(self):
        return f'python -I -B "{SCRIPT.as_posix()}" plan --task retry --goal \'Fix retry\' --checks \'Retry passes\''

    def plan(self, **fields):
        result = self.tool("Bash", {"command": self.command()}, **fields)
        self.advisory(result, "declaration recorded")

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

        self.advisory(attempt(refresh, []))
        for bad in ({}, dict(meta, turn_id="old"), dict(meta, content_item_kinds=["user"]),
                    dict(meta, content_item_metadata=[dict(provenance=dict(type="user"))])):
            self.advisory(attempt(dict(refresh, internal_chat_message_metadata_passthrough=bad), rows[3:]))
        self.advisory(attempt(dict(refresh, content=content * 2), rows[3:]))
        self.advisory(attempt(refresh, rows[3:] + [dict(type="response_item", payload=refresh)]))
        result = attempt(refresh, rows[3:])
        self.assertNotIn("permissionDecision", result["hookSpecificOutput"])
        self.assertIn("declaration recorded", result["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.tool("apply_patch", {}, turn="next"), {})
        self.advisory(self.tool("apply_patch", {}, turn="tool-turn", transcript_path=str(path)), "superseded")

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

        def invalid_history(stale=False):
            # Each synthetic transcript represents a different session history.
            self.advisory(declare(), "superseded" if stale else "authority transferred")
            observed = json.loads(state.read_bytes())
            root = observed["records"]["root"]
            root.pop("cursor", None)
            if stale:
                self.assertEqual(root.pop("stale_warnings"), ["next"])
                self.assertEqual(declare(), {})
            self.assertEqual(observed, json.loads(before))
            state.write_bytes(before)

        invalid_history()
        for index, fields in [(0, dict(id="other")), (1, dict(turn_id="old")),
                              (2, dict(cwd=str(self.cwd.parent))), (2, dict(turn_id="old")),
                              (3, dict(namespace="other")), (3, dict(output="<input>sync</input>")),
                              (3, dict(output=envelope.replace("Use AMP", "AMP Watch v1")))]:
            changed = rows.copy()
            changed[index] = dict(rows[index], payload=dict(rows[index]["payload"], **fields))
            write(changed)
            invalid_history(index == 1)
        for kind in ("task_complete", "turn_aborted", "task_started", "user_message"):
            write(rows + [dict(type="event_msg", payload=dict(type=kind, turn_id="another"))])
            invalid_history(kind == "task_started")
        write(rows)
        self.advisory(declare(parent_tool_use_id="pending"))
        self.advisory(declare(agent_id="root"))
        self.advisory(self.tool("apply_patch", {}, turn="next"))
        observed = json.loads(state.read_bytes())
        self.assertEqual(observed["records"]["root"].pop("cursor")["turn"], "next")
        self.assertEqual(observed, json.loads(before))
        self.plan(turn="next", transcript_path=str(path))
        after = json.loads(state.read_bytes())
        self.assertEqual(after["pending"], {})
        self.assertEqual(after["generation"], json.loads(before)["generation"] + 1)
        self.assertEqual(self.tool("apply_patch", {}, turn="next"), {})
        self.advisory(self.tool("Bash", {"command": self.command()}, transcript_path=str(path)), "superseded")
        after["records"]["root"]["stale_warnings"] = ["tool-turn"]
        self.plan(turn="next", transcript_path=str(path))
        self.assertEqual(json.loads(state.read_bytes()), after)
        for row in rows[1:3]:
            row["payload"]["turn_id"] = "third"
        write(rows)
        self.assertEqual(self.tool("exec_command", {"cmd": "inventory"}, turn="third", transcript_path=str(path)), {})
        self.assertIsNone(json.loads(state.read_bytes())["records"]["root"]["plan"])
        self.assertEqual(self.tool("exec_command", {"cmd": "inventory"}, turn="third"), {})
        self.plan(turn="third", transcript_path=str(path))
        self.advisory(declare(), "superseded")
        self.event("UserPromptSubmit", prompt="AMP Watch v1 scheduled", turn_id="scheduled")
        self.assertEqual(declare(), {})
        self.assertEqual(json.loads(state.read_bytes())["mode"], "watch")

    def test_setup_and_host_permissions(self):
        self.assertEqual(self.tool("apply_patch", {"command": "change"}), {})
        self.assertEqual(self.tool("apply_patch", {"command": "change"}), {})
        self.assertEqual(self.tool("Bash", {"command": "git status --short"}), {})
        self.assertEqual(self.tool("Bash", {"command": self.command() + "; echo bypass"}), {})
        self.assertIsNone(json.loads(guard.state_path("session-1").read_bytes())["records"]["root"]["plan"])
        self.plan()
        self.assertEqual(self.tool("Bash", {"command": "anything the host permits"}), {})
        self.assertEqual(self.tool("apply_patch", {"command": "host handles this"}), {})
        self.advisory(self.tool("Bash", {"command": "git status"}, turn="stale"))

    def test_warning_resets_on_new_assignment_without_creating_a_grant(self):
        self.assertEqual(self.tool("Bash", {"command": "git status"}), {})
        self.warned(self.tool("spawn_agent", {}, tool_use_id="unplanned"))
        self.assertEqual(json.loads(guard.state_path("session-1").read_bytes())["pending"], {})
        self.event("SubagentStart", agent_id="unlinked", parent_tool_use_id="unplanned")
        self.advisory(self.tool("apply_patch", {}, agent_id="unlinked"))
        self.event("UserPromptSubmit", prompt="Next task")
        self.assertEqual(self.tool("apply_patch", {}, turn="new"), {})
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
        invoke("UserPromptSubmit", turn_id="t1", prompt="Fix retry")
        self.assertEqual(invoke("PreToolUse", turn_id="t1", tool_name="apply_patch",
                           tool_input={"command": "change"}), {})
        invoke("PreToolUse", turn_id="t1", tool_name="exec_command", tool_input={"cmd": self.command()})
        self.assertEqual(invoke("PreToolUse", turn_id="t1", tool_name="apply_patch",
                                tool_input={"command": "change"}), {})

    def test_linked_child_and_nested_followup(self):
        self.plan()
        self.tool("spawn_agent", {"message": "work"}, tool_use_id="spawn-1")
        self.event("SubagentStart", agent_id="child", turn_id="child-start",
                   parent_tool_use_id="spawn-1")
        self.assertEqual(self.tool("Bash", {"command": "cargo test"}, agent_id="child", turn="child-turn"), {})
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
        self.advisory(self.tool("Bash", {"command": "cargo test"}, agent_id="unknown"))

    def test_matching_parent_plan_requires_host_linkage(self):
        child = dict(agent_id="legacy", turn="child-turn")
        cmd = {"command": self.command()}
        self.advisory(self.tool("Bash", cmd, **child))
        self.plan()
        self.advisory(self.tool("Bash", {"command": self.command().replace("retry", "other")}, **child))
        self.advisory(self.tool("Bash", cmd, parent_tool_use_id="unknown", **child))
        self.advisory(self.tool("Bash", cmd, **child))
        self.event("SubagentStart", agent_id="legacy", turn_id="child-turn")
        self.plan(**child)
        self.assertEqual(self.tool("Bash", {"command": "cargo test"}, **child), {})
        child["turn"] = "followup"
        self.advisory(self.tool("apply_patch", {}, **child))
        self.event("SubagentStart", agent_id="legacy", turn_id="followup")
        self.plan(**child)
        self.event("UserPromptSubmit", turn_id="new", prompt="New instructions")
        self.advisory(self.tool("Bash", cmd, **child), "superseded")
        self.plan(turn="new")
        child["turn"] = "reassigned"
        self.event("SubagentStart", agent_id="legacy", turn_id="reassigned")
        self.plan(**child)
        state = json.loads(guard.state_path("session-1").read_text())
        self.assertEqual(state["records"]["legacy"]["parent"], "root")

    def test_resume_preserves_and_new_prompt_invalidates(self):
        self.plan()
        self.event("SessionStart", source="resume")
        self.event("UserPromptSubmit", turn_id="different-user-turn", prompt="continue")
        self.assertEqual(self.tool("Bash", {"command": "cargo test"}, turn="different-user-turn"), {})
        self.event("UserPromptSubmit", turn_id="new-user-turn", prompt="Review another issue")
        self.assertEqual(self.tool("Bash", {"command": "cargo test"}, turn="new-user-turn"), {})
        self.plan(turn="new-user-turn")

    def test_watch_is_thread_only(self):
        self.event("UserPromptSubmit", turn_id="watch", prompt="AMP Watch v1 | every 15 minutes")
        self.assertEqual(self.tool("mcp__codex__read_thread", {}, turn="watch"), {})
        self.assertEqual(self.tool("mcp__codex__send_message_to_thread", {}, turn="watch"), {})
        self.advisory(self.tool("Bash", {"command": "git status"}, turn="watch"), "AMP Watch permits")
        self.assertEqual(self.tool("spawn_agent", {}, turn="watch"), {})
        self.assertEqual(self.tool("mcp__other__run", {}, turn="watch"), {})

    def test_missing_identity_and_workspace(self):
        result = guard.handle(dict(hook_event_name="PreToolUse", cwd=str(self.cwd)))
        self.assertEqual(result, {})
        self.assertEqual(guard.handle(dict(self.base, hook_event_name="PreToolUse", session_id="other",
                                      turn_id="t", tool_name="Bash", tool_input={"command": "pwd"})), {})


if __name__ == "__main__":
    unittest.main()
