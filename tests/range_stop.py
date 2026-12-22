import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/amp/scripts"))
import range_stop as hook


class ScopedStop(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        root = self.home/"warlink"
        root.mkdir()
        (self.home/"sessions").mkdir()
        sid, turn = str(uuid4()), str(uuid4())
        self.log = self.home/"sessions"/("rollout-" + sid + ".jsonl")
        self.event = dict(session_id=sid, turn_id=turn, cwd=str(root),
                          hook_event_name="Stop", stop_hook_active=False,
                          last_assistant_message="The grip still fails. The next check is contact.",
                          transcript_path=str(self.log))
        self.scope = self.home/"amp-luna-trial"/"range-stop.json"
        self.scope.parent.mkdir()
        self.scope.write_text(json.dumps(dict(session_id=sid, turn_id=turn, root=str(root),
            until=150, read_only=True, prompt_sha256=hashlib.sha256(b"private-canary").hexdigest())))
        self.append("turn_context", turn_id=turn)
        self.append("response_item", type="function_call_output", namespace="codex_app",
                    name="send_message_to_thread", output="<input>private-canary</input>")

    def append(self, kind, **payload):
        with self.log.open("a") as f:
            f.write(json.dumps(dict(type=kind, payload=payload))+"\n")

    def call(self, now=100, **changes):
        return hook.decide(dict(self.event, **changes), self.home, lambda: now)

    def test_one_shot(self):
        answer = self.call()
        self.assertEqual(answer["decision"], "block")
        self.assertNotIn("private-canary", str(answer))
        self.assertEqual(self.call(), {})

    def test_remaining_uncertainty_requires_explicit_followup(self):
        msg = "The next safe check is a distance test. The remaining uncertainty is surface placement."
        self.assertFalse(self.call(last_assistant_message=msg))
        data = json.loads(self.scope.read_text())
        data.update(allow_uncertainty=True, record_decision=True)
        self.scope.write_text(json.dumps(data))
        self.assertFalse(self.call(last_assistant_message="The comparison passed."))
        note = next(self.scope.parent.glob("stop-*.jsonl")).read_text()
        self.assertNotIn("comparison", note)
        self.assertIn("no-signal", note)
        self.assertEqual(self.call(last_assistant_message=msg)["decision"], "block")

    def test_held(self):
        for word in ("waiting for approval", "blocked", "stop now", "need your input"):
            self.assertFalse(self.call(last_assistant_message=self.event["last_assistant_message"]+" "+word))

    def test_scope(self):
        for kw in (dict(now=150), dict(agent_id="child"), dict(stop_hook_active=True),
                   dict(turn_id=str(uuid4())), dict(session_id=str(uuid4())), dict(cwd=str(self.home)),
                   dict(last_assistant_message="The test passed.")):
            self.assertFalse(self.call(**kw))

    def test_unproven_with_available_check(self):
        data = json.loads(self.scope.read_text())
        data["allow_uncertainty"] = True
        self.scope.write_text(json.dumps(data))
        self.assertFalse(self.call(last_assistant_message="This does not establish contact."))
        self.assertFalse(self.call(last_assistant_message="This does not establish contact. The next check requires your approval."))
        self.assertEqual(self.call(last_assistant_message="This doesn\u2019t prove contact. Next check: compare the control.")["decision"], "block")

    def test_steering(self):
        self.append("response_item", type="message", role="user")
        self.assertFalse(self.call())

    def test_missing_scope(self):
        self.scope.unlink()
        self.assertFalse(self.call())

    def test_changed_request(self):
        self.log.write_text(self.log.read_text().replace("private-canary", "other"))
        self.assertFalse(self.call())

    def test_concurrent(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(sum(bool(x) for x in pool.map(lambda _: self.call(), range(10))), 1)


if __name__ == "__main__":
    unittest.main()
