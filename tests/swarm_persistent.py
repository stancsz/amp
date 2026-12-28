import pathlib
import sys
import unittest
import json
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/amp/scripts"))
import swarm_confirmation

class PersistentDefaults(unittest.TestCase):
    def test_approval_defaults_to_detached(self):
        proposal = swarm_confirmation.approval_proposal(ROOT, ROOT, "goal")
        self.assertEqual(json.loads(proposal.splitlines()[1])["execution"], "detached")

    def test_foreground_scope(self):
        proposal = swarm_confirmation.approval_proposal(ROOT, ROOT, "goal", detached=False)
        self.assertEqual(json.loads(proposal.splitlines()[1])["execution"], "foreground")

class StaleIntervention(unittest.TestCase):
    def setUp(self):
        import tempfile
        from unittest.mock import Mock
        import swarm_runtime as runtime
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.host = Mock()
        self.host.active_turn.return_value = "turn-1"
        self.run = runtime.Runtime(root, root, "unused", self.host, 300, 2)
        self.run.s = {"phase": "engineer", "round": 1, "threads": {"engineer": "thread"},
                      "baseline": runtime.workspace_snapshot(root)}
        self.run.j.guard = Mock()
        self.run.persist = Mock()
        self.beat = {"check_progress": ["review"]}

    def test_two_unchanged_inspections_steer_once(self):
        self.run.inspect_progress(self.beat)
        self.host.steer.assert_not_called()
        self.run.inspect_progress(self.beat)
        self.host.steer.assert_called_once()
        self.assertEqual(self.host.steer.call_args.args[:2], ("thread", "turn-1"))
        self.run.inspect_progress(self.beat)
        self.host.steer.assert_called_once()

    def test_new_changes_and_revocation_prevent_steering(self):
        from unittest.mock import patch
        self.run.inspect_progress(self.beat)
        with patch("swarm_runtime.workspace_snapshot", return_value={"changed": "hash"}):
            self.run.write = lambda *args, **kwargs: None
            self.run.inspect_progress(self.beat)
        self.host.steer.assert_not_called()
        self.run.inspect_progress(self.beat)
        self.run.j.guard.side_effect = RuntimeError("revoked")
        with self.assertRaisesRegex(RuntimeError, "revoked"):
            self.run.inspect_progress(self.beat)
        self.host.steer.assert_not_called()

    def test_uncertain_steer_never_repeats(self):
        self.run.inspect_progress(self.beat)
        self.host.steer.side_effect = RuntimeError("uncertain")
        with self.assertRaisesRegex(RuntimeError, "uncertain"):
            self.run.inspect_progress(self.beat)
        self.run.inspect_progress(self.beat)
        self.host.steer.assert_called_once()

    def test_transport_binds_expected_turn(self):
        import swarm_codex
        from unittest.mock import patch
        client = swarm_codex.Codex(pathlib.Path.cwd())
        client._active_turns["thread"] = "turn-1"
        with patch.object(client, "_write") as write:
            def respond(request):
                client._steer_responses.put({"id": request["id"], "result": {"turnId": "turn-1"}})
            write.side_effect = respond
            client.steer("thread", "turn-1", "next check")
            self.assertEqual(write.call_args.args[0]["params"]["expectedTurnId"], "turn-1")
            with self.assertRaises(swarm_codex.CodexError):
                client.steer("thread", "old", "next check")
            self.assertEqual(write.call_count, 1)


if __name__ == "__main__":
    unittest.main()
