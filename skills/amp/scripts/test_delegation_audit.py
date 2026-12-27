"""Synthetic tests for delegation_audit; no real session data is loaded."""

import json
from pathlib import Path
import tempfile
import unittest

import delegation_audit as audit


def record(kind, payload, ordinal):
    return {"ordinal": ordinal, "payload": {"type": kind, **payload}}


class DelegationAuditTests(unittest.TestCase):
    def test_exec_patch_headers_and_indirect_commands(self):
        entries = [
            {
                "type": "response_item",
                "payload": {
                    "type": "custom_tool_call",
                    "name": "exec",
                    "input": "tools.apply_patch(`*** Begin Patch\\n*** Update File: README.md\\n*** End Patch`)",
                },
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "custom_tool_call",
                    "name": "exec",
                    "input": "tools.apply_patch(`*** Begin Patch\\n*** Update File: code.py\\n*** End Patch`)",
                },
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "custom_tool_call",
                    "name": "exec",
                    "input": "eval(load('run'))(; git push origin staging)",
                },
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "patches.jsonl"
            path.write_text("\n".join(json.dumps(x) for x in entries), encoding="utf-8")
            result = audit.inspect(path)
        events = result["segments"][0]["shell"]
        self.assertEqual(events[0]["categories"], ["authoring_candidate"])
        self.assertEqual(events[1]["categories"], ["engineering_write"])
        self.assertEqual(
            events[2]["categories"], ["indirect_execution_review", "git_push"]
        )

    def test_classification_and_quoted_control(self):
        self.assertEqual(
            audit.classify("git push --dry-run origin main"), ["git_push_dry_run"]
        )
        self.assertEqual(audit.classify("git push origin main"), ["git_push"])
        self.assertIn("packaging", audit.classify("Compress-Archive a.zip out.zip"))
        self.assertIn("media_processing", audit.classify("ffmpeg -i in out"))
        self.assertIn("read_only", audit.classify("ffprobe media"))
        self.assertIn("engineering_write", audit.classify("Set-Content file value"))
        self.assertIn("read_only", audit.classify("Get-Content 'git push'"))
        self.assertNotIn("git_push", audit.classify("Get-Content 'git push'"))
        self.assertEqual(audit.classify("mystery-command"), ["unknown"])

    def test_inspect_multiple_commands_and_privacy(self):
        entries = [
            record("session_meta", {"session_id": "synthetic"}, 1),
            record(
                "world_state",
                {"state": {"agents_md": {"text": "整块授权 gpt-6-luna"}}},
                2,
            ),
            {
                "type": "response_item",
                "payload": {
                    "type": "custom_tool_call",
                    "name": "exec",
                    "input": "text(await tools.exec_command({cmd:`git status; Set-Content secret.txt token`}))",
                },
                "ordinal": 3,
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "custom_tool_call",
                    "name": "exec",
                    "input": "text(await tools.exec_command({cmd:`Compress-Archive a.zip x.zip; ffmpeg -i a b`}))",
                },
                "ordinal": 4,
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "custom_tool_call",
                    "name": "other",
                    "input": "unrelated git push phrase",
                },
                "ordinal": 5,
            },
            record("compacted", {}, 6),
            {
                "type": "response_item",
                "payload": {
                    "type": "custom_tool_call",
                    "name": "exec",
                    "input": "text(await tools.exec_command({cmd:`git push --dry-run origin x; git push origin x`}))",
                },
                "ordinal": 7,
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "synthetic.jsonl"
            path.write_text("\n".join(json.dumps(x) for x in entries), encoding="utf-8")
            result = audit.inspect(path)
        self.assertEqual(len(result["segments"]), 2)
        self.assertEqual(len(result["agents_rules"]), 1)
        cats0 = [c for x in result["segments"][0]["shell"] for c in x["categories"]]
        cats1 = [c for x in result["segments"][1]["shell"] for c in x["categories"]]
        self.assertIn("engineering_write", cats0)
        self.assertIn("packaging", cats0)
        self.assertIn("media_processing", cats0)
        self.assertIn("git_push_dry_run", cats1)
        self.assertIn("git_push", cats1)
        serialized = json.dumps(result)
        self.assertNotIn("secret.txt", serialized)
        self.assertNotIn("token", serialized)
        self.assertNotIn("unrelated git push phrase", serialized)

    def test_top_level_events_inheritance_and_corruption(self):
        entries = [
            {
                "type": "session_meta",
                "payload": {
                    "session_id": "child",
                    "forked_from_id": "parent",
                    "forked_from_ordinal_exclusive": 10,
                },
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "name": "spawn_agent",
                    "arguments": "{}",
                },
                "ordinal": 9,
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "name": "spawn_agent",
                    "arguments": "{}",
                },
                "ordinal": 11,
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "name": "followup_task",
                    "arguments": "{}",
                },
                "ordinal": 12,
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "name": "send_message",
                    "arguments": "{}",
                },
                "ordinal": 13,
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "name": "exec_command",
                    "arguments": json.dumps({"cmd": "git push --dry-run origin main"}),
                },
                "ordinal": 14,
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "name": "exec_command",
                    "arguments": json.dumps({"cmd": "Set-Content private.txt value"}),
                },
                "ordinal": 15,
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "custom_tool_call",
                    "name": "other",
                    "input": "ignore",
                },
                "ordinal": 16,
            },
            {"type": "compacted", "ordinal": 17},
            {
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "name": "exec_command",
                    "arguments": json.dumps({"cmd": "ffmpeg -i a b"}),
                },
                "ordinal": 18,
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "child.jsonl"
            path.write_text(
                "\n".join(json.dumps(x) for x in entries) + "\n{broken\n",
                encoding="utf-8",
            )
            result = audit.inspect(path)
        self.assertTrue(result["forked"])
        self.assertEqual(result["malformed_records"], 1)
        self.assertEqual(len(result["segments"]), 2)
        self.assertEqual(
            result["segments"][0]["delegation"],
            {"spawn_agent": 1, "followup_task": 1, "send_message": 1},
        )
        self.assertEqual(
            result["segments"][0]["shell"][0]["categories"], ["git_push_dry_run"]
        )
        self.assertIn(
            "engineering_write", result["segments"][0]["shell"][1]["categories"]
        )
        self.assertEqual(
            result["segments"][1]["shell"][0]["categories"], ["media_processing"]
        )
        self.assertEqual(result["unknown_commands"], 0)
        self.assertEqual(result["agents_rules"], [])

    def test_ledger_quota_cases(self):
        from delegation_audit import audit_ledger
        self.assertEqual(audit_ledger(None)["status"], "unknown")
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"ledger.json"
            path.write_text("bad",encoding="utf8")
            self.assertIn("ledger_invalid",audit_ledger(path)["issues"])
            base={"kind":"agent_recovery","evidence_ref":"e","scope":"s","exit_condition":"x","started_at":"2026-01-01T10:00:00+00:00"}
            def run(rows):
                path.write_text(json.dumps({"task_id":"t","interventions":rows}),encoding="utf8")
                return audit_ledger(path)
            self.assertEqual(run([])["count"],0)
            self.assertEqual(run([])["remaining"],3)
            rows=[dict(base,number=i) for i in range(1,4)]
            self.assertEqual(run(rows)["status"],"complete")
            self.assertEqual(run(rows)["remaining"],0)
            # Failed/retried work remains two numbered interventions.
            self.assertEqual(run([dict(base,number=1),dict(base,number=2)])["count"],2)
            fourth=dict(base,number=4)
            self.assertIn("approval_missing",run([dict(base,number=i) for i in range(1,4)]+[fourth])["issues"])
            late=dict(fourth,approval_ref="a",approved_at="2026-01-01T10:00:00+00:00")
            self.assertIn("approval_not_prior",run([dict(base,number=i) for i in range(1,4)]+[late])["issues"])
            timely=dict(fourth,approval_ref="a",approved_at="2026-01-01T09:59:00+00:00")
            fifth=dict(base,number=5,approval_ref="a",approved_at="2026-01-01T09:59:00+00:00")
            self.assertIn("approval_reused",run([dict(base,number=i) for i in range(1,4)]+[timely,fifth])["issues"])
            ineligible=dict(base,number=1,kind="other")
            self.assertIn("kind_not_eligible",run([ineligible])["issues"])
            self.assertIsNone(run([dict(base,number=2)])["remaining"])
            self.assertIn("numbering_invalid",run([dict(base,number=2)])["issues"])
            self.assertIn("field_missing",run([dict(base,number=1,scope="   ")])["issues"])
            self.assertIn("started_at_invalid",run([dict(base,number=1,started_at="2026-01-01T10:00:00")])["issues"])
            path.write_text(json.dumps({"task_id":"   ","interventions":[]}),encoding="utf8")
            self.assertEqual(audit_ledger(path)["status"],"unknown")
            exact=dict(base,number=4,approval_ref="X",approved_at=base["started_at"])
            self.assertIn("approval_not_prior",run([dict(base,number=i) for i in range(1,4)]+[exact])["issues"])


if __name__ == "__main__":
    unittest.main()
