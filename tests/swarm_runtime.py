"""Offline checks for the Codex Swarm approval and continuation boundary."""
import sys
import subprocess
import time
import contextlib
import io
import json
import os
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
from types import SimpleNamespace
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/amp/scripts"))
from swarm_confirmation import approval_proposal, verify_approval
from swarm_runtime import Runtime, validate_checks, checks_passed, worker_timeout, main
from swarm_codex import Codex, CodexError, mxc_explicitly_disabled


class ApprovalTests(unittest.TestCase):
    def test_provenance_and_scope(self):
        cwd = Path.cwd()
        journal = cwd / "journal"
        proposal = approval_proposal(cwd, journal, "fix")
        def thread(reply="approve", role="userMessage"):
            return {"id": "origin", "cwd": str(cwd), "turns": [
                {"items": [{"type": "agentMessage", "text": proposal}]},
                {"items": [{"type": role, "content": [{"type": "text", "text": reply}],
                            "text": reply}]}]}
        self.assertTrue(verify_approval(thread(), "origin", cwd, journal, "fix"))
        data = thread()
        reminder = "**Swarm has not launched.** The goal is blocked pending your explicit approval.\n\nReply **approve** to authorize the scoped live run above. I’ll then launch the workers and show actual progress."
        data["turns"].insert(1, {"items": [{"type": "agentMessage", "text": reminder}]})
        self.assertTrue(verify_approval(data, "origin", cwd, journal, "fix"))
        data["turns"].insert(1, {"items": [{"type": "userMessage", "content": [{"type": "text", "text": "stop"}]}]})
        self.assertFalse(verify_approval(data, "origin", cwd, journal, "fix"))
        self.assertTrue(verify_approval(thread("I approve, launch it"), "origin", cwd, journal, "fix"))
        self.assertFalse(verify_approval(thread(), "origin", cwd, journal, "fix",
                                         checks=[["python", "test.py"]]))
        self.assertFalse(verify_approval(thread(), "origin", cwd, journal, "fix", interval=301))
        for reply in ("I approve, launch it if tests pass", "I do not approve", "yes, but wait"):
            self.assertFalse(verify_approval(thread(reply), "origin", cwd, journal, "fix"))
        for data, identity, goal, resume in [
            (thread("stop"), "origin", "fix", False),
            (thread(role="agentMessage"), "origin", "fix", False),
            (thread(), "other", "fix", False),
            (thread(), "origin", "different", False),
            (thread(), "origin", "fix", True),
        ]:
            self.assertFalse(verify_approval(data, identity, cwd, journal, goal, resume))
        data = thread()
        data["cwd"] = str(cwd / "other")
        self.assertFalse(verify_approval(data, "origin", cwd, journal, "fix"))
        data = thread()
        data["turns"].append({"items": [{"type": "userMessage", "content": [
            {"type": "text", "text": "stop"}]}]})
        self.assertFalse(verify_approval(data, "origin", cwd, journal, "fix"))

    def test_transport_sandbox(self):
        self.assertEqual(Codex(Path.cwd())._settings()["sandbox"], "read-only")
        self.assertEqual(Codex(Path.cwd(), writable=True)._settings()["sandbox"], "workspace-write")

    def test_effective_policy_is_checked_before_worker_turn(self):
        cwd = Path.cwd()
        valid = {"cwd": str(cwd), "model": "gpt-6-luna", "approvalPolicy": "never",
                 "sandbox": {"type": "workspaceWrite", "networkAccess": False,
                             "writableRoots": [str(cwd)]}, "thread": {"id": "worker"}}
        host = Codex(cwd, writable=True)
        host._check_policy(valid)
        for invalid in (
            {**valid, "sandbox": {"type": "readOnly"}},
            {**valid, "sandbox": {"type": "workspaceWrite", "networkAccess": True}},
            {**valid, "sandbox": {"type": "workspaceWrite", "writableRoots": [str(cwd.parent)]}},
            {**valid, "approvalPolicy": "on-request"},
            {**valid, "cwd": str(cwd.parent)},
            {k: v for k, v in valid.items() if k != "sandbox"},
        ):
            with self.subTest(invalid=invalid):
                calls = []
                def request(method, params):
                    calls.append(method)
                    return invalid
                host._request = request
                with self.assertRaises(CodexError):
                    host.start("Engineer")
                self.assertEqual(calls, ["thread/start"])
                calls.clear()
                with self.assertRaises(CodexError):
                    host.turn("worker", "implement")
                self.assertEqual(calls, ["thread/resume"])
        reader = Codex(cwd)
        reader._check_policy({**valid, "sandbox": {"type": "readOnly"}})

    def test_preflight_is_ephemeral_and_never_starts_turn(self):
        cwd = Path.cwd()
        host = Codex(cwd, writable=True)
        calls = []
        def request(method, params):
            calls.append((method, params))
            return {"cwd": str(cwd), "model": "gpt-6-luna", "approvalPolicy": "never",
                    "sandbox": {"type": "readOnly"}, "thread": {"id": "probe"}}
        host._request = request
        with self.assertRaisesRegex(CodexError, "effective sandbox"):
            host.preflight()
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "thread/start")
        self.assertTrue(calls[0][1]["ephemeral"])

    def test_preflight_failure_leaves_no_journal_or_ownership(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checks = root / "checks.json"
            checks.write_text(json.dumps([[sys.executable, "-V"]]))
            probe = MagicMock()
            probe.__enter__.return_value = probe
            probe.preflight.side_effect = CodexError("effective sandbox incompatible")
            args = ["swarm_runtime", str(root), "--cwd", str(root), "--goal", "fix",
                    "--checks", str(checks), "--approval-thread", "origin"]
            with patch("sys.argv", args), patch("swarm_confirmation.confirm_launch", return_value=True), \
                    patch("swarm_codex.Codex", return_value=probe), \
                    patch("swarm_runtime.Ownership.acquire") as acquire, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(), 1)
                acquire.assert_not_called()
            self.assertFalse((root / ".amp").exists())

    def test_windows_native_fallback_is_process_only_and_respects_opt_out(self):
        host = Codex(Path.cwd(), writable=True)
        with patch("swarm_codex.os", SimpleNamespace(name="nt")), \
                patch("swarm_codex.shutil.which", return_value="codex"), \
                patch.object(host, "_connect") as connect, patch.object(host, "close") as close, \
                patch.object(host, "_request", side_effect=[{"status": "notConfigured"}, {}, {"status": "ready"}]), \
                patch("swarm_codex.mxc_explicitly_disabled", return_value=False):
            self.assertIs(host.__enter__(), host)
            self.assertEqual(connect.call_args_list[0].args, ("codex",))
            self.assertEqual(connect.call_args_list[1].kwargs, {"prefer_mxc": True})
            close.assert_called_once()
        with patch("swarm_codex.os", SimpleNamespace(name="nt")), \
                patch("swarm_codex.shutil.which", return_value="codex"), \
                patch.object(host, "_connect") as connect, patch.object(host, "close"), \
                patch.object(host, "_request", return_value={"status": "notConfigured"}), \
                patch("swarm_codex.mxc_explicitly_disabled", return_value=True):
            with self.assertRaises(CodexError):
                host.__enter__()
            self.assertEqual(connect.call_count, 1)
        with patch("swarm_codex.os", SimpleNamespace(name="nt")), \
                patch("swarm_codex.shutil.which", return_value="codex"), \
                patch.object(host, "_connect"), patch.object(host, "close"), \
                patch.object(host, "_request", side_effect=[{"status": "notConfigured"}, {}, {"status": "updateRequired"}]), \
                patch("swarm_codex.mxc_explicitly_disabled", return_value=False):
            with self.assertRaisesRegex(CodexError, "not ready"):
                host.__enter__()
        with patch("swarm_codex.os", SimpleNamespace(name="nt")), \
                patch("swarm_codex.shutil.which", return_value="codex"), \
                patch.object(host, "_connect") as connect, patch.object(host, "close"), \
                patch("swarm_codex.mxc_explicitly_disabled", return_value=False), \
                patch.object(host, "_request", side_effect=[{"status": "notConfigured"},
                    {"config": {"features": {"prefer_mxc": False}}, "origins": {"features.prefer_mxc": {}}}]):
            with self.assertRaisesRegex(CodexError, "explicitly disabled"):
                host.__enter__()
            self.assertEqual(connect.call_count, 1)

    def test_native_opt_out_in_user_or_project_config(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            home.mkdir()
            workspace = root / "workspace"
            workspace.mkdir()
            with patch.dict(os.environ, {"CODEX_HOME": str(home)}):
                self.assertFalse(mxc_explicitly_disabled(workspace))
                (home / "config.toml").write_text("[features]\nprefer_mxc = false\n")
                self.assertTrue(mxc_explicitly_disabled(workspace))
                (home / "config.toml").unlink()
                (workspace / ".codex").mkdir()
                (workspace / ".codex/config.toml").write_text("[features]\nprefer_mxc = false\n")
                self.assertTrue(mxc_explicitly_disabled(workspace))

    def test_host_records_only_successful_current_turn_commands(self):
        host = Codex(Path.cwd())
        host._threads.add("qa")
        host._request = lambda *_: {"turn": {"id": "current"}}
        def command(turn, code, text):
            return {"method": "item/completed", "params": {"threadId": "qa", "turnId": turn,
                    "item": {"type": "commandExecution", "exitCode": code, "command": text}}}
        events = iter([command("old", 0, "old"), command("current", 1, "failed"),
                       command("current", 0, "test"),
                       {"method": "turn/completed", "params": {"threadId": "qa",
                        "turn": {"id": "current", "status": "completed", "items": [
                            {"type": "agentMessage", "text": "done"}]}}}])
        host._receive = lambda _: next(events)
        self.assertEqual(host.turn("qa", "verify"), "done")
        self.assertEqual(host.completed_checks["qa"], ["test"])

    def test_interval_limits_and_resume_mismatch(self):
        for interval in (0, 1, 299, 3600, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                worker_timeout(interval)
        self.assertGreater(worker_timeout(300), 0)
        self.assertGreater(worker_timeout(900), 0)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".amp").mkdir()
            import json
            (root / ".amp/swarm-runtime.json").write_text(json.dumps({
                "goal": "fix", "max_rounds": 4, "duration": 3600, "interval": 900,
                "checks": [["test"]], "check_timeout": 900}))
            script = Path(__file__).resolve().parents[1] / "skills/amp/scripts/swarm_runtime.py"
            result = subprocess.run([sys.executable, str(script), str(root), "--cwd", str(root),
                                     "--interval", "300", "--describe-approval"],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("heartbeat interval must match", result.stderr)


class Flow(Runtime):
    def __init__(self, root, passes):
        super().__init__(root, root, "unused", None, 1, 3)
        self.root = root
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        self.passes = iter(passes)
        self.events = []
        self.messages = {}
        self.j = self
        self.s = {"phase": "plan", "round": 1, "max_rounds": 3, "goal": "fix",
                  "beats": 0, "results": {}, "threads": {"qa": "qa"}, "baseline": {},
                  "expires": time.time() + 60, "check_timeout": 10,
                  "checks": [[sys.executable, "-c",
                              "from pathlib import Path; assert Path('result.txt').read_text() == 'fixed'"]]}
        self.host = SimpleNamespace(completed_checks={"qa": ["python -m unittest"]})

    def initialize(self):
        pass

    def persist(self):
        pass

    def heartbeat(self):
        self.s["beats"] += 1

    def call(self, verb):
        assert verb == "report"
        return {"summary": {"complete": ("verify", True) in self.events, "messages": self.messages}}

    def guard(self):
        pass

    def send(self, key, sender, recipient, body, instructions, fields, allow_peer=False, handoff=None):
        self.messages[key] = {"from": sender, "to": recipient, "status": "acknowledged", **(handoff or {})}
        return {"summary": "acknowledged"}

    def write(self, verb, key, **data):
        if verb == "verify":
            self.events.append((verb, data["passed"]))
        else:
            self.events.append((verb, key))

    def collaborate(self, key, sender, recipient, body, instructions, fields):
        self.messages[key] = {"from": sender, "to": recipient, "status": "acknowledged"}
        self.s.setdefault("exchange_refs", {})[key] = ["runtime:" + key]
        self.events.append((recipient, key))
        if recipient == "engineer":
            assert "implemented changes" in instructions
            (self.root / "result.txt").write_text("fixed" if self.s["round"] > 1 else "partial")
            return {"proposal": "result.txt updated"}
        if recipient == "qa":
            assert "A proposal alone is a failure" in instructions
            observed = (self.root / "result.txt").read_text()
            return {"passed": next(self.passes) and observed == "fixed", "evidence": "read result.txt"}
        return {"summary": "next"}


class ContinuationTests(unittest.TestCase):
    def test_legacy_cli_probe_fails_closed(self):
        from swarm_runtime import check_cli
        class Legacy:
            def __init__(self, executable, directory):
                self.directory = directory
            def write(self, *args, **kwargs):
                pass
            def call(self, verb):
                return {"authorized": True}
        with patch("swarm_runtime.Journal", Legacy):
            with self.assertRaisesRegex(RuntimeError, "durable handoff support"):
                check_cli("legacy-amp")

    def test_handoff_requires_exact_durable_ack(self):
        with tempfile.TemporaryDirectory() as directory:
            flow = Flow(Path(directory), [True, True])
            flow.run()
            flow.require_results(2)
            flow.messages["r2-feedback"]["status"] = "sent"
            with self.assertRaisesRegex(RuntimeError, "acknowledgment"):
                flow.require_results(2)
            flow.messages["r2-feedback"]["status"] = "acknowledged"
            flow.messages["r2-feedback"]["revision"] = 1
            with self.assertRaisesRegex(RuntimeError, "acknowledgment"):
                flow.require_results(2)

    def test_completed_recovery_is_bounded_and_uncertain_is_never_retried(self):
        from swarm_codex import CompletedWithoutAnswer, DeliveryUncertain
        runtime = Runtime.__new__(Runtime)
        runtime.s = {"phase": "engineer", "round": 1, "threads": {"engineer": "e"}}
        runtime.cwd = Path.cwd()
        runtime.owner = None
        runtime.j = SimpleNamespace(guard=lambda: None)
        runtime.check_approval = lambda: None
        runtime.dispatch_guard = lambda action: None
        calls = []
        def turn(thread, prompt):
            calls.append(prompt)
            if len(calls) == 1:
                runtime.host.completed_checks[thread] = ["test"]
                raise CompletedWithoutAnswer("turn-1")
            return '{"proposal":"report"}'
        runtime.host = SimpleNamespace(turn=turn, completed_checks={})
        with patch("swarm_runtime.workspace_snapshot", side_effect=[{}, {"file": "changed"}, {"file": "changed"}]), contextlib.redirect_stderr(io.StringIO()):
            self.assertIn("proposal", runtime.invoke_turn("engineer", "work"))
        self.assertIn("Do not perform new work", calls[1])
        self.assertEqual(runtime.host.completed_checks["e"], ["test"])
        calls.clear()
        def uncertain(thread, prompt):
            calls.append(prompt)
            raise DeliveryUncertain("unknown")
        runtime.host.turn = uncertain
        with patch("swarm_runtime.workspace_snapshot", return_value={}), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(DeliveryUncertain):
                runtime.invoke_turn("engineer", "work")
        self.assertEqual(len(calls), 1)

    def test_no_work_gets_one_actionable_retry(self):
        runtime = Runtime.__new__(Runtime)
        runtime.s = {"phase": "engineer", "round": 1, "threads": {"engineer": "e"}}
        runtime.cwd, runtime.owner = Path.cwd(), None
        runtime.j = SimpleNamespace(guard=lambda: None)
        runtime.check_approval = lambda: None
        runtime.dispatch_guard = lambda action: None
        calls = []
        def turn(thread, prompt):
            calls.append(prompt)
            return '{"status":"no_work"}'
        runtime.host = SimpleNamespace(turn=turn, completed_checks={})
        with patch("swarm_runtime.workspace_snapshot", return_value={}), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "meaningful work"):
                runtime.invoke_turn("engineer", "work")
        self.assertEqual(len(calls), 2)
        self.assertIn("Complete the assigned work", calls[1])

    def test_plausible_work_claim_without_evidence_is_retried_once(self):
        for role, reply in (("engineer", '{"proposal":"working on it"}'),
                            ("qa", '{"passed":true,"evidence":"looks good"}')):
            with self.subTest(role=role):
                runtime = Runtime.__new__(Runtime)
                runtime.s = {"phase": role, "round": 1, "threads": {role: "thread"}}
                runtime.cwd, runtime.owner = Path.cwd(), None
                runtime.j = SimpleNamespace(guard=lambda: None)
                runtime.check_approval = lambda: None
                runtime.dispatch_guard = lambda action: None
                calls = []
                def turn(thread, prompt):
                    calls.append(prompt)
                    return reply
                runtime.host = SimpleNamespace(turn=turn, completed_checks={})
                with patch("swarm_runtime.workspace_snapshot", return_value={}), contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaisesRegex(RuntimeError, "recovery did not deliver"):
                        runtime.invoke_turn(role, "work")
                self.assertEqual(len(calls), 2)

    def test_peer_followup_preserves_assignment_evidence(self):
        for role, final in (("engineer", '{"proposal":"implemented"}'),
                            ("qa", '{"passed":true,"evidence":"checked"}')):
            with self.subTest(role=role):
                runtime = Runtime.__new__(Runtime)
                runtime.s = {"phase": role, "round": 1, "threads": {role: "thread"}}
                runtime.cwd, runtime.owner = Path.cwd(), None
                calls = []
                def turn(thread, prompt):
                    calls.append(prompt)
                    if len(calls) == 1:
                        runtime.host.completed_checks[thread] = ["test"]
                        return '{"peer":"other","question":"why"}'
                    runtime.host.completed_checks[thread] = []
                    return final
                runtime.host = SimpleNamespace(turn=turn, completed_checks={})
                snapshots = [{}, {"file": "changed"}] if role == "engineer" else [{}]
                with patch("swarm_runtime.workspace_snapshot", side_effect=snapshots), contextlib.redirect_stderr(io.StringIO()):
                    runtime.invoke_turn(role, "ask", "turn-r1-" + ("assignment" if role == "engineer" else "review"))
                    runtime.invoke_turn(role, "return", "turn-r1-" + ("assignment" if role == "engineer" else "review") + "-peer0-return")
                self.assertEqual(len(calls), 2)
                self.assertEqual(runtime.host.completed_checks["thread"], ["test"])

    def test_rejected_submit_has_no_submitted_event(self):
        class Rejected(Flow):
            def write(self, verb, key, **data):
                if verb == "submit":
                    raise RuntimeError("submit rejected")
                return super().write(verb, key, **data)
        with tempfile.TemporaryDirectory() as directory:
            flow = Rejected(Path(directory), [True])
            stream = io.StringIO()
            with contextlib.redirect_stderr(stream), self.assertRaisesRegex(RuntimeError, "submit rejected"):
                flow.run()
            self.assertNotIn("event=submitted", stream.getvalue())

    def test_cached_and_rejected_turns_do_not_announce_begin(self):
        runtime = Runtime.__new__(Runtime)
        runtime.s = {"phase": "engineer", "round": 1, "results": {"cached": "ok"}, "pending": []}
        runtime.owner = None
        runtime.check_approval = lambda: None
        runtime.j = SimpleNamespace(guard=lambda: None)
        runtime.persist = lambda: None
        def reject(action):
            raise RuntimeError("rejected")
        runtime.dispatch_guard = reject
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream):
            self.assertEqual(runtime.turn("cached", "engineer", ""), "ok")
            self.assertEqual(runtime.turn("cached", "orchestrator", ""), "ok")
            with self.assertRaisesRegex(RuntimeError, "rejected"):
                runtime.turn("new", "engineer", "")
            with self.assertRaisesRegex(RuntimeError, "rejected"):
                runtime.turn("new-orchestrator", "orchestrator", "")
        self.assertNotIn("event=begin", stream.getvalue())

    def test_visible_progress_is_separate_from_json_and_redacted(self):
        with tempfile.TemporaryDirectory() as directory:
            flow = Flow(Path(directory), [True, True])
            flow.s["goal"] = "private goal text"
            stderr, stdout = io.StringIO(), io.StringIO()
            with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(stdout):
                flow.run()
            events = stderr.getvalue()
            self.assertIn("event=phase", events)
            self.assertIn("event=checks", events)
            self.assertIn("round=2", events)
            self.assertNotIn("private goal text", events)
            self.assertEqual(stdout.getvalue(), "")

    def test_dispatched_turn_announces_begin_once(self):
        runtime = Runtime.__new__(Runtime)
        runtime.s = {"phase": "engineer", "round": 1, "threads": {"engineer": "thread"}}
        runtime.host = SimpleNamespace(turn=lambda thread, prompt: "result", completed_checks={})
        runtime.cwd = Path.cwd()
        runtime.s["threads"]["engineer"] = "thread"
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), patch("swarm_runtime.workspace_snapshot", return_value={}):
            self.assertEqual(runtime.invoke_turn("engineer", "private"), "result")
        self.assertEqual(stream.getvalue().count("event=begin"), 1)

    def test_waiting_is_liveness_only_and_flushes(self):
        class Stream(io.StringIO):
            def __init__(self):
                super().__init__()
                self.flushes = 0
            def flush(self):
                self.flushes += 1
                super().flush()
        runtime = Runtime.__new__(Runtime)
        runtime.s = {"phase": "engineer", "round": 2}
        stream = Stream()
        with contextlib.redirect_stderr(stream):
            self.assertEqual(runtime.waiting("engineer", 0, 0, now=29), 0)
            self.assertEqual(runtime.waiting("engineer", 0, 0, now=30), 30)
            self.assertEqual(runtime.waiting("engineer", 0, 30, now=59), 30)
        self.assertIn("event=waiting", stream.getvalue())
        self.assertIn("elapsed_seconds=30", stream.getvalue())
        self.assertNotIn("event=phase", stream.getvalue())
        self.assertEqual(stream.flushes, 1)

    def setUp(self):
        # Isolate disposable repositories from inherited Git command overrides.
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
        self.environment = patch.dict(os.environ, clean, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_failed_review_returns_to_implementation(self):
        with tempfile.TemporaryDirectory() as directory:
            flow = Flow(Path(directory), [True, True])
            result = flow.run()
            self.assertEqual(flow.s["phase"], "done")
            self.assertEqual(flow.s["round"], 2)
            self.assertEqual([e for e in flow.events if e[0] == "verify"],
                             [("verify", False), ("verify", True)])
            self.assertEqual((Path(directory) / "result.txt").read_text(), "fixed")
            self.assertIn("report", result)

    def test_unverified_work_never_finishes(self):
        with tempfile.TemporaryDirectory() as directory:
            flow = Flow(Path(directory), [False, False, False])
            with self.assertRaisesRegex(RuntimeError, "round limit"):
                flow.run()
            self.assertNotEqual(flow.s["phase"], "done")

    def test_missing_host_check_never_finishes(self):
        with tempfile.TemporaryDirectory() as directory:
            flow = Flow(Path(directory), [True, True, True])
            flow.host.completed_checks.clear()
            with self.assertRaisesRegex(RuntimeError, "round limit"):
                flow.run()
            self.assertIn("No successful QA command", flow.s["feedback"])

    def test_unchanged_workspace_never_finishes(self):
        class NoChange(Flow):
            def collaborate(self, key, sender, recipient, body, instructions, fields):
                self.s.setdefault("exchange_refs", {})[key] = ["runtime:" + key]
                if recipient == "engineer":
                    return {"proposal": "suggested fix"}
                if recipient == "qa":
                    return {"passed": True, "evidence": "looks good"}
                return {"summary": "next"}
        with tempfile.TemporaryDirectory() as directory:
            flow = NoChange(Path(directory), [])
            with self.assertRaisesRegex(RuntimeError, "round limit"):
                flow.run()
            self.assertIn("No workspace change", flow.s["feedback"])

    def test_unrelated_change_and_successful_qa_command_cannot_finish(self):
        class Unrelated(Flow):
            def collaborate(self, key, sender, recipient, body, instructions, fields):
                self.s.setdefault("exchange_refs", {})[key] = ["runtime:" + key]
                if recipient == "engineer":
                    (self.root / "unrelated.txt").write_text("changed")
                    return {"proposal": "changed unrelated file"}
                if recipient == "qa":
                    return {"passed": True, "evidence": "claimed success"}
                return {"summary": "next"}
        with tempfile.TemporaryDirectory() as directory:
            flow = Unrelated(Path(directory), [])
            with self.assertRaisesRegex(RuntimeError, "round limit"):
                flow.run()
            self.assertIn("Approved acceptance command failed", flow.s["feedback"])
            self.assertNotEqual(flow.s["check_results"][0]["exit_code"], 0)

    def test_check_validation_and_exact_results(self):
        for value in (None, [], ["python test.py"], [[]], [[""]], [["cmd", "/c", "echo ok"]]):
            with self.assertRaises(ValueError):
                validate_checks(value)
        self.assertFalse(checks_passed([["test"]], [{"argv": ["other"], "exit_code": 0}]))
        self.assertFalse(checks_passed([["test"]], [{"argv": ["test"], "exit_code": 0, "timeout": True}]))

    def test_acceptance_command_timeout(self):
        with tempfile.TemporaryDirectory() as directory:
            flow = Flow(Path(directory), [])
            flow.s["checks"] = [[sys.executable, "-c", "import time; time.sleep(10)"]]
            flow.s["check_timeout"] = 1
            results = flow.run_checks()
            self.assertTrue(results[0]["timeout"])
            self.assertFalse(checks_passed(flow.s["checks"], results))


if __name__ == "__main__":
    unittest.main()
