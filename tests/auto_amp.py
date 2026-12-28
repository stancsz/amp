"""Warlink replay with intercepted provider and isolated task storage."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/amp/scripts"))
import auto_amp as hook
import install_hook


class Automatic(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root/"WarlinkRange").mkdir()
        self.home = self.root/"profile"/".codex"
        self.path = self.home/"sessions/rollout-replay.jsonl"
        self.path.parent.mkdir(parents=True)
        self.path.touch()
        self.event = dict(hook_event_name="PostToolUse", cwd=str(self.root),
                          transcript_path=str(self.path), session_id="replay",
                          tool_name="Bash", tool_input={"command":"private-canary"},
                          tool_response={"exit_code":0})
        self.sent = []

    def ask(self, packet, marker, attachments, journal):
        self.assertNotIn(b"private-canary", packet)
        self.assertFalse(attachments)
        self.assertEqual(hook.consult.context_issues(json.loads(packet)), [])
        self.sent.append(json.loads(packet))
        return dict(state="advice-pending-verification", advice="Test the control", model="gpt-6.2-sol", receipt_file="fixture")

    def call(self, i=1, t=0):
        return hook.handle(dict(self.event, tool_use_id=str(i)), self.root, self.home, self.ask, lambda:t)

    def append(self, **payload):
        with self.path.open("a", encoding="utf8") as f:
            f.write(json.dumps(dict(type="response_item", payload=payload))+"\n")

    def say(self, text, role="assistant"):
        self.append(type="message", role=role, phase="commentary", content=[dict(text=text)])

    def bind(self):
        self.append(type="custom_tool_call", input="python 'scripts/workspace.py' reload")
        return hook.workspace.scaffold(self.root,"reload",self.home/"project-notes")[1]

    def test_routing(self):
        self.assertEqual(hook.tier_for("repeat", True), "routine")
        self.assertEqual(hook.tier_for("shared", False), "routine")
        self.assertEqual(hook.tier_for("deformation", True), "strong")
        self.assertEqual(hook.tier_for("grip", True), "strong")

    def test_reload(self):
        self.bind()
        self.say("The localized change compiles in both targets.")
        self.assertIsNone(self.call())
        self.say("The cap change compiled, but the matched renders do not show a clear improvement; the contact pose still reads as four rounded, tightly packed pads. private-canary")
        self.assertIn("Test the control", self.call(2))
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["grip"]])
        self.assertIsNone(self.call(3))
        self.assertEqual(len(self.sent),1)

    def test_replacement(self):
        self.say("The bind-pose capture is clean, while the Range-driven capture is distorted.")
        self.assertIn("gpt-6.2-sol", self.call())
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["deformation"]])

    def test_without_kickoff(self):
        self.event["tool_response"] = "Process exited with code 1"
        self.assertIsNone(self.call())
        self.assertIsNone(self.call())
        self.assertIn("gpt-6.2-sol", self.call(2))
        self.assertIsNone(self.call(3))

    def test_success_resets(self):
        self.event["tool_response"] = dict(exit_code=1)
        self.call()
        self.event["tool_response"] = dict(exit_code=0)
        self.call(2)
        self.event["tool_response"] = dict(exit_code=1)
        self.call(3)
        self.assertFalse(self.sent)

    def test_stall(self):
        self.bind()
        self.event["tool_response"] = dict(exit_code=1)
        self.call()
        self.event["tool_input"] = "b"
        self.call(2, 480)
        self.event["tool_input"] = "c"
        self.assertIn("gpt-6.2-sol", self.call(3, 901))

    def test_no_calls(self):
        self.say("Do not call Astra.", "user")
        self.say("The fix made no visible difference.")
        self.assertIsNone(self.call())
        self.assertFalse(self.sent)

    def test_unmatched(self):
        self.bind().with_name("consultation.01.once").touch()
        self.say("The wrist and fingers are still wrong.")
        self.assertIn("held", self.call())
        self.assertFalse(self.sent)

    def test_scope(self):
        self.say("The fix made no visible difference.")
        self.event["cwd"] = str(self.home)
        self.assertIsNone(self.call())
        self.event["cwd"] = str(self.root)
        self.event["session_id"] = "unrelated"
        self.assertIsNone(self.call())
        self.assertFalse(self.sent)

    def test_configured_command(self):
        import os
        import subprocess
        import shlex
        self.bind().with_name("consultation.01.once").touch()
        self.say("The relaxation adjustment made no visible difference to finger contact.")
        install_hook.install(self.root/".codex", "selected", [self.root], self.root)
        body = json.loads((self.root/".codex/hooks.json").read_bytes())
        cmd = body["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
        event = dict(self.event, tool_use_id="test")
        env = dict(os.environ, HOME=str(self.home.parent), USERPROFILE=str(self.home.parent))
        proc = subprocess.run(cmd if os.name == "nt" else shlex.split(cmd), env=env,
                              input=json.dumps(event).encode(), capture_output=True, check=True)
        answer = json.loads(proc.stdout)["hookSpecificOutput"]
        self.assertEqual(answer["hookEventName"],"PostToolUse")
        self.assertIn("held", answer["additionalContext"])

    def test_project_only(self):
        install_hook.install(self.root/".codex", "selected", [self.root], self.root)
        install_hook.install(self.root/".codex", "selected", [self.root], self.root)
        self.assertFalse((self.home/"hooks.json").exists())
        file = self.root/".codex/hooks.json"
        command = json.loads(file.read_bytes())["hooks"]["PostToolUse"][0]["hooks"][0]
        self.assertIn("auto_amp.py",command["command"])
        file.write_text(json.dumps({"hooks":{"PostToolUse":[{"hooks":[dict(command, command="auto_amp.py --mode detect")]}]}}))
        with self.assertRaises(ValueError):
            install_hook.install(self.root/".codex", "selected", [self.root], self.root)


if __name__ == "__main__":
    unittest.main()
