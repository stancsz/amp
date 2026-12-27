"""Offline protocol tests for the Codex transport."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "swarm_codex", Path(__file__).resolve().parents[1] / "skills/amp/scripts/swarm_codex.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CodexTests(unittest.TestCase):
    def setUp(self):
        self.client = module.Codex(Path.cwd(), timeout=0.1)

    def test_start_pins_settings_and_names_persistent_thread(self):
        responses = [{"thread": {"id": "t1"}, "model": "gpt-6-luna"}, {}]
        with patch.object(self.client, "_request", side_effect=responses) as request:
            self.assertEqual(self.client.start("Engineer - API"), "t1")
        start, name = request.call_args_list
        self.assertEqual(start.args[0], "thread/start")
        self.assertEqual(start.args[1]["sandbox"], "read-only")
        self.assertEqual(start.args[1]["approvalPolicy"], "never")
        self.assertFalse(start.args[1]["ephemeral"])
        self.assertEqual(name.args, ("thread/name/set", {"threadId": "t1", "name": "Engineer - API"}))

    def test_wrong_model_rejected(self):
        with self.assertRaises(module.CodexError):
            self.client._thread_id({"thread": {"id": "t"}, "model": "other"})

    def test_new_thread_uses_item_events_without_resume(self):
        self.client._threads.add("t")
        self.client._events.extend([
            {"method": "item/completed", "params": {"threadId": "other", "turnId": "u",
                "item": {"type": "agentMessage", "text": "wrong"}}},
            {"method": "item/completed", "params": {"threadId": "t", "turnId": "u",
                "item": {"type": "agentMessage", "text": "done", "phase": "final_answer"}}},
            {"method": "turn/completed", "params": {"threadId": "t",
                "turn": {"id": "u", "status": "completed", "items": []}}}])
        with patch.object(self.client, "_request", return_value={"turn": {"id": "u"}}) as request:
            self.assertEqual(self.client.turn("t", "hello"), "done")
        self.assertEqual(request.call_count, 1)
        self.assertEqual(request.call_args.args[1]["effort"], "medium")

    def test_timeout_after_dispatch_is_uncertain(self):
        with patch.object(self.client, "_request", side_effect=[
            {"thread": {"id": "t"}, "model": "gpt-6-luna"}, {"turn": {"id": "u"}}]):
            with self.assertRaises(module.DeliveryUncertain):
                self.client.turn("t", "hello")

    def test_server_request_is_rejected(self):
        self.client._queue.put({"id": 99, "method": "approval/request", "params": {}})
        with patch.object(self.client, "_write") as write:
            self.assertEqual(self.client._receive(__import__("time").monotonic() + 1), {})
        self.assertEqual(write.call_args.args[0]["error"]["code"], -32601)

    def test_invalid_input_never_dispatches(self):
        with patch.object(self.client, "_request") as request:
            with self.assertRaises(module.CodexError):
                self.client.turn("", "hello")
            request.assert_not_called()



class ConfirmationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            "confirmation", Path(__file__).resolve().parents[1] / "skills/amp/scripts/swarm_confirmation.py")
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def confirm(self):
        return self.mod.confirm_parallel(Path("project"), Path("old"), Path("new"), "run", "goal\nother")

    def test_ci_fails_closed(self):
        with patch.dict(self.mod.os.environ, {"CI": "true"}), patch.object(self.mod, "_windows_confirm") as dialog:
            self.assertFalse(self.confirm())
            dialog.assert_not_called()

    def test_windows_cancel_and_accept(self):
        with patch.dict(self.mod.os.environ, {}, clear=True), patch.object(self.mod.sys, "platform", "win32"):
            with patch.object(self.mod, "_windows_confirm", side_effect=[False, True]) as dialog:
                self.assertFalse(self.confirm())
                self.assertTrue(self.confirm())
                self.assertIn("goal other", dialog.call_args.args[0])

    def test_native_default_no(self):
        import ctypes
        from types import SimpleNamespace
        from unittest.mock import Mock
        station = Mock(return_value=1)
        query = Mock()
        def fill(handle, index, ptr, size, needed):
            ptr._obj.flags = 1
            return 1
        query.side_effect = fill
        native = SimpleNamespace(GetProcessWindowStation=station, GetUserObjectInformationW=query,
                                 MessageBoxW=Mock(return_value=7))
        with patch.object(ctypes, "windll", SimpleNamespace(user32=native), create=True):
            self.assertFalse(self.mod._windows_confirm("test"))
        self.assertEqual(native.MessageBoxW.call_args.args[-1], 0x124)

    def test_error_fails_closed(self):
        with patch.dict(self.mod.os.environ, {}, clear=True), patch.object(self.mod.sys, "platform", "win32"):
            with patch.object(self.mod, "_windows_confirm", side_effect=OSError):
                self.assertFalse(self.confirm())

if __name__ == "__main__":
    unittest.main()
