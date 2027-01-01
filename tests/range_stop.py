import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/amp/scripts"))
import range_stop as hook


class ScopedStop(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        root = self.home/"unrelated-project-name"
        root.mkdir()
        nested = root/"explicit-cwd"
        nested.mkdir()
        outside = self.home/"unlisted-cwd"
        outside.mkdir()
        unlisted_child = root/"unlisted-child"
        unlisted_child.mkdir()
        (self.home/"sessions").mkdir()
        sid, turn = str(uuid4()), str(uuid4())
        self.log = self.home/"sessions"/("rollout-" + sid + ".jsonl")
        self.event = dict(session_id=sid, turn_id=turn, cwd=str(root),
                          hook_event_name="Stop", stop_hook_active=False,
                          last_assistant_message="The grip still fails. The next check is contact.",
                          transcript_path=str(self.log))
        self.scope = self.home/"amp-luna-trial"/"range-stop.json"
        self.scope.parent.mkdir()
        self.scope.write_text(json.dumps(dict(scope_version=2, session_id=sid, turn_id=turn,
            root=str(root), allowed_cwds=[str(root), str(nested)], until=150, read_only=True,
            prompt_sha256=hashlib.sha256(b"private-canary").hexdigest())))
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
        self.assertEqual(set(answer), {"systemMessage"})
        self.assertNotIn("private-canary", str(answer))
        self.assertEqual(self.call(), {})

    def test_isolated_registered_command_loads_handler(self):
        scope = json.loads(self.scope.read_text())
        scope["until"] = time.time() + 600
        self.scope.write_text(json.dumps(scope))
        script = Path(hook.__file__).resolve()
        result = subprocess.run([sys.executable, "-I", "-B", str(script)],
            input=json.dumps(self.event), text=True, capture_output=True,
            env=dict(os.environ, CODEX_HOME=str(self.home)), check=True)
        self.assertEqual(result.stderr, "")
        self.assertEqual(set(json.loads(result.stdout)), {"systemMessage"})

    def test_direct_scope_requires_exact_prompt_without_steering(self):
        scope = json.loads(self.scope.read_text())
        scope.update(scope_version=3, request_kind="direct")
        self.scope.write_text(json.dumps(scope))
        turn = self.event["turn_id"]
        digest = hashlib.sha256(b"private-canary").hexdigest()

        def user(*texts):
            self.append("response_item", type="message", role="user",
                        content=[dict(type="input_text", text=t) for t in texts])

        self.log.unlink()
        self.append("turn_context", turn_id=turn)
        user("# AGENTS.md instructions\n\n<INSTRUCTIONS>rules</INSTRUCTIONS>",
             "<environment_context>cwd</environment_context>")
        user("private-canary")
        self.assertTrue(hook.unchanged_direct_request(self.log, turn, digest))
        self.assertEqual(set(self.call()), {"systemMessage"})
        user("additional steering")
        self.assertFalse(hook.unchanged_direct_request(self.log, turn, digest))
        self.assertFalse(self.call())

    def test_direct_scope_rejects_missing_or_ambiguous_evidence(self):
        turn = self.event["turn_id"]
        digest = hashlib.sha256(b"private-canary").hexdigest()
        for kind, payload in (
            ("response_item", dict(type="message", role="user",
                                   content=[dict(type="input_text", text="different")])),
            ("event_msg", dict(type="user_message", message="steering")),
            ("response_item", dict(type="function_call_output", namespace="codex_app",
                                   name="send_message_to_thread", output="delegation")),
        ):
            with self.subTest(kind=kind, payload=payload):
                self.log.unlink()
                self.append("turn_context", turn_id=turn)
                self.append(kind, **payload)
                self.assertFalse(hook.unchanged_direct_request(self.log, turn, digest))
        self.log.unlink()
        self.append("turn_context", turn_id=turn)
        self.assertFalse(hook.unchanged_direct_request(self.log, turn, digest))

    def test_direct_scope_rejects_named_delegation_calls_and_outputs(self):
        turn = self.event["turn_id"]
        digest = hashlib.sha256(b"private-canary").hexdigest()
        for kind in ("function_call", "function_call_output"):
            with self.subTest(kind=kind):
                self.log.unlink()
                self.append("turn_context", turn_id=turn)
                self.append("response_item", type="message", role="user",
                            content=[dict(type="input_text", text="private-canary")])
                self.assertTrue(hook.unchanged_direct_request(self.log, turn, digest))
                self.append("response_item", type=kind, namespace="codex_app",
                            name="send_message_to_thread", call_id="fixture-call")
                self.append("response_item", type="function_call_output",
                            call_id="fixture-call", output="delivered")
                self.assertFalse(hook.unchanged_direct_request(self.log, turn, digest))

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
        self.assertEqual(set(self.call(last_assistant_message=msg)), {"systemMessage"})

    def test_held(self):
        for word in ("waiting for approval", "blocked", "stop now", "need your input"):
            self.assertFalse(self.call(last_assistant_message=self.event["last_assistant_message"]+" "+word))

    def test_scope(self):
        for kw in (dict(now=150), dict(agent_id="child"), dict(stop_hook_active=True),
                   dict(turn_id=str(uuid4())), dict(session_id=str(uuid4())), dict(cwd=str(self.home)),
                   dict(last_assistant_message="The test passed.")):
            self.assertFalse(self.call(**kw))

    def test_portable_exact_cwd_authority(self):
        data = json.loads(self.scope.read_text())
        self.event["cwd"] = data["allowed_cwds"][1]
        self.assertEqual(set(self.call()), {"systemMessage"})
        self.scope.write_text(json.dumps(data))
        self.assertFalse(self.call(cwd=str(self.home/"unlisted-cwd")))
        self.assertFalse(self.call(cwd=str(self.home/"unrelated-project-name"/"unlisted-child")))

    def test_missing_or_unknown_cwd_authority_fails_closed(self):
        original = json.loads(self.scope.read_text())
        for change in ({"scope_version": None}, {"scope_version": 1}, {"scope_version": 3},
                       {"allowed_cwds": None}, {"allowed_cwds": []},
                       {"allowed_cwds": [str(self.home/"unlisted-cwd")]},
                       {"allowed_cwds": [original["root"], str(self.home/"unlisted-cwd")]}):
            data = dict(original)
            data.update(change)
            self.scope.write_text(json.dumps(data))
            self.assertFalse(self.call(), change)

    def test_unproven_with_available_check(self):
        data = json.loads(self.scope.read_text())
        data["allow_uncertainty"] = True
        self.scope.write_text(json.dumps(data))
        self.assertFalse(self.call(last_assistant_message="This does not establish contact."))
        self.assertFalse(self.call(last_assistant_message="This does not establish contact. The next check requires your approval."))
        self.assertEqual(set(self.call(last_assistant_message="This doesn\u2019t prove contact. Next check: compare the control.")), {"systemMessage"})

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
