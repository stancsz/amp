"""Runtime integration checks. Set AMP_SWARM_TEST_BIN to an offline-built amp binary."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BIN = ROOT / "target/debug" / ("amp.exe" if os.name == "nt" else "amp")
if "AMP_SWARM_TEST_BIN" not in os.environ and DEFAULT_BIN.is_file():
    os.environ["AMP_SWARM_TEST_BIN"] = str(DEFAULT_BIN)

SCRIPT = Path(__file__).resolve().parents[1] / "skills/amp/scripts/swarm_runtime.py"
spec = importlib.util.spec_from_file_location("swarm_runtime", SCRIPT)
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


class FakeHost:
    def __init__(self, fail_first=False, slow=False):
        self.starts, self.turns = [], []
        self.fail_first, self.slow = fail_first, slow

    def start(self, title):
        self.starts.append(title)
        return "thread-" + title

    def turn(self, thread, prompt):
        self.turns.append((thread, prompt))
        if 'Return {"proposal"' in prompt:
            if self.slow:
                time.sleep(0.3)
            return '{"proposal":"Use a guard before reactivation and test both states."}'
        if 'Independently review' in prompt:
            if self.fail_first:
                self.fail_first = False
                return '{"passed":false,"evidence":"Missing healthy control."}'
            return '{"passed":true,"evidence":"Guard and healthy control satisfy the goal."}'
        return '{"summary":"Review the current assignment and verification."}'


class PeerHost(FakeHost):
    def __init__(self, asker="qa", target="engineer"):
        super().__init__()
        self.asker, self.target = asker, target
        self.asked = False

    def turn(self, thread, prompt):
        self.turns.append((thread, prompt))
        if "Supervise this bounded" in prompt:
            return '{"summary":"Continue review."}'
        if 'Return {"answer"' in prompt:
            return '{"answer":"Corrected guard with control."}'
        actor = "qa" if "Independently review" in prompt else (
            "engineer" if 'Return {"proposal"' in prompt else "orchestrator")
        if actor == self.asker and not self.asked:
            self.asked = True
            return json.dumps({"peer": self.target, "question": "Clarify expected control."})
        if actor == "qa":
            return '{"passed":true,"evidence":"Corrected control covers healthy path."}'
        if actor == "engineer":
            return '{"proposal":"Initial guard."}'
        return '{"summary":"Continue review."}'


@unittest.skipUnless(os.environ.get("AMP_SWARM_TEST_BIN"), "set AMP_SWARM_TEST_BIN")
class PeerTests(unittest.TestCase):
    def test_peer_exchange_revisits_threads_and_journals(self):
        for asker, target in [("qa", "engineer"), ("engineer", "qa"),
                              ("qa", "orchestrator"), ("orchestrator", "engineer")]:
            with self.subTest(asker=asker, target=target), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)
                host = PeerHost(asker, target)
                run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 2)
                run.setup("Review guard")
                result = run.run()
                self.assertTrue(result["report"]["summary"]["complete"])
                prompts = [p for _, p in host.turns]
                self.assertTrue(any("Same-swarm directory" in p for p in prompts))
                self.assertTrue(any("peer request" in p for p in prompts))
                events = [entry["event"] for entry in run.j.call("history")]
                messages = [e for e in events if e.get("op") == "message"]
                self.assertTrue(any(m["actor"] == asker and m["to"] == target for m in messages))
                self.assertTrue(any(m["actor"] == target and m["to"] == asker for m in messages))
                self.assertEqual(len(messages), len([e for e in events if e.get("op") == "ack"]))
                self.assertEqual(result["peer_exchanges"][0]["answer"], "Corrected guard with control.")
                if asker in ("engineer", "qa"):
                    op = "submit" if asker == "engineer" else "verify"
                    event = next(e for e in events if e.get("op") == op)
                    self.assertTrue(any("-return" in ref for ref in event["evidence"]))
                self.assertTrue(any("Corrected guard with control." in p for p in prompts))
                turns = len(host.turns)
                resumed = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 2)
                resumed.setup(None)
                self.assertEqual(resumed.run(), result)
                self.assertEqual(len(host.turns), turns)


    def test_author_correction_requires_resubmission_and_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            host = PeerHost("qa", "engineer")
            run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 3)
            run.setup("Review guard")
            run.run()
            self.assertEqual(run.s["round"], 2)
            assignments = [p for _, p in host.turns if 'Return {"proposal"' in p]
            self.assertTrue(any("Corrected guard with control." in p for p in assignments))

    def test_qa_orchestrator_consult_requires_resubmission(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            host = PeerHost("qa", "orchestrator")
            run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 3)
            run.setup("Review guard")
            run.run()
            self.assertEqual(run.s["round"], 2)

    def test_directory_revision_change_blocks_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            host = FakeHost()
            run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 2)
            run.setup("Goal")
            directory = run.directory
            call = run.j.call
            def changed_directory():
                value = directory()
                def changed_call(verb, data=None):
                    result = call(verb, data)
                    if verb == "context":
                        result["task"]["revision"] = 4
                    return result
                run.j.call = changed_call
                return value
            run.directory = changed_directory
            with self.assertRaisesRegex(RuntimeError, "revision"):
                run.run()
            self.assertFalse(any('Return {"proposal"' in p for _, p in host.turns))
            self.assertEqual(run.s["pending"], [])

    def test_dispatch_rechecks_grant_after_pending(self):
        for remove in (True, False):
            with self.subTest(remove=remove), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)
                host = FakeHost()
                run = runtime.Runtime(path, path, "unused", host, 900, 2)
                run.setup("Goal")
                run.s["threads"] = {"engineer": "worker"}
                def guard():
                    return {"grant_revision": 2 if run.s["pending"] and not remove else 1,
                            "grant": {"actions": [] if remove and run.s["pending"] else ["message"], "models": ["luna-medium"]}}
                run.j.guard = guard
                with self.assertRaisesRegex(RuntimeError, "grant"):
                    run.turn("worker-turn", "engineer", "test")
                self.assertEqual(host.turns, [])
                self.assertEqual(run.s["pending"], [])

    def test_crash_after_failed_verify_replays_without_new_turn(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            host = FakeHost(fail_first=True)
            run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 3)
            run.setup("Review guard")
            write = run.write
            def crash(verb, *args, **kwargs):
                result = write(verb, *args, **kwargs)
                if verb == "verify" and not kwargs["passed"]:
                    raise RuntimeError("simulated crash")
                return result
            run.write = crash
            with self.assertRaisesRegex(RuntimeError, "simulated crash"):
                run.run()
            resumed = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 3)
            resumed.setup(None)
            self.assertTrue(resumed.run()["report"]["summary"]["complete"])

    def test_invalid_target_and_exchange_cap(self):
        class PersistentQA(PeerHost):
            def turn(self, thread, prompt):
                if "Supervise this bounded" in prompt:
                    return '{"summary":"Continue review."}'
                self.turns.append((thread, prompt))
                if 'Return {"answer"' in prompt:
                    return '{"answer":"Specific answer."}'
                if "Independently review" in prompt:
                    return json.dumps({"peer": self.target, "question": "Clarify."})
                return '{"proposal":"Initial guard."}' if 'Return {"proposal"' in prompt else '{"summary":"Done."}'
        for target, error in [("unknown", "invalid peer target"), ("qa", "invalid peer target"),
                              ("engineer", "peer exchange limit reached")]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)
                host = PersistentQA("qa", target)
                run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 2)
                run.setup("Review guard")
                with self.assertRaisesRegex(RuntimeError, error):
                    run.run()
                asks = [p for _, p in host.turns if 'Return {"answer"' in p]
                self.assertEqual(len(asks), 2 if target == "engineer" else 0)

    def test_revocation_during_peer_request_stops_routing(self):
        class Revoked(PeerHost):
            def turn(self, thread, prompt):
                result = super().turn(thread, prompt)
                if '"peer"' in result:
                    run.j.guard = lambda: (_ for _ in ()).throw(RuntimeError("revoked"))
                return result
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            host = Revoked("qa", "engineer")
            run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 2)
            run.setup("Review guard")
            with self.assertRaisesRegex(RuntimeError, "revoked"):
                run.run()
            self.assertFalse(any('Return {"answer"' in p for _, p in host.turns))

    def test_uncertain_peer_turn_is_not_redispatched(self):
        class Disconnect(PeerHost):
            def turn(self, thread, prompt):
                if 'Return {"answer"' in prompt:
                    raise RuntimeError("disconnected")
                return super().turn(thread, prompt)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            host = Disconnect("qa", "engineer")
            run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 2)
            run.setup("Review guard")
            with self.assertRaisesRegex(RuntimeError, "disconnected"):
                run.run()
            resumed = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 900, 2)
            with self.assertRaisesRegex(RuntimeError, "uncertain host actions.*peer0-ask"):
                resumed.setup(None)


class ReplyTests(unittest.TestCase):
    def test_worker_timeout_allows_scheduled_heartbeat(self):
        self.assertEqual(runtime.worker_timeout(900), 1860)
        self.assertEqual(runtime.worker_timeout(5), 180)
        self.assertEqual(runtime.worker_timeout(2000), 3600)
        for value in [0, -1, float("nan"), float("inf"), 3600]:
            with self.assertRaises(ValueError):
                runtime.worker_timeout(value)

    def test_title_ends_at_sentence_or_word(self):
        self.assertEqual(runtime.thread_title("Engineer", "Fix the guard. Then test it."),
                         "Engineer - Fix the guard.")
        title = runtime.thread_title("QA", "Review " + "dependency " * 20)
        self.assertTrue(title.endswith("dependency…"))
        self.assertNotIn("dependen…", title)

    def test_strict_reply(self):
        self.assertEqual(runtime.parse_reply('{"passed":true}', {"passed": bool}), {"passed": True})
        for value in ['{"passed":1}', 'plain text', '{"passed":true,"extra":1}']:
            with self.assertRaises(RuntimeError):
                runtime.parse_reply(value, {"passed": bool})


class PendingTests(unittest.TestCase):
    def test_crash_in_timed_heartbeat_preserves_both_actions(self):
        child = """
import os, sys, threading
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
from swarm_runtime import Runtime
class Worker:
    def turn(self, thread, prompt):
        threading.Event().wait()
class Orchestrator:
    def turn(self, thread, prompt):
        os._exit(77)
path = Path(sys.argv[2])
run = Runtime(path, path, "unused", Worker(), 0.1, 1, Orchestrator())
run.setup("Crash probe")
run.s["threads"] = {"engineer": "worker", "orchestrator": "orchestrator"}
run.j.guard = lambda: {"grant_revision": 1, "grant": {"actions": ["message", "tick"], "models": ["luna-medium"]}}
run.j.call = lambda *args: {}
run.persist()
run.turn("turn-worker", "engineer", "synthetic")
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            result = subprocess.run([sys.executable, "-B", "-c", child, str(SCRIPT), str(path)],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 77, result.stderr)
            state = json.loads((path / ".amp/swarm-runtime.json").read_text(encoding="utf-8"))
            self.assertEqual(state["pending"], ["turn-worker", "heartbeat-0"])
            resumed = runtime.Runtime(path, path, "unused", None, 0.1, 1)
            with self.assertRaisesRegex(RuntimeError, "turn-worker, heartbeat-0"):
                resumed.setup(None)

    def test_successful_heartbeat_keeps_worker_pending_until_finished(self):
        import threading
        release = threading.Event()
        class Worker:
            def turn(self, thread, prompt):
                if not release.wait(5):
                    raise RuntimeError("heartbeat did not complete")
                return "worker result"
        class Orchestrator:
            def turn(self, thread, prompt):
                return '{"summary":"Check worker"}'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            run = runtime.Runtime(path, path, "unused", Worker(), 0.1, 1, Orchestrator())
            run.setup("Goal")
            run.s["threads"] = {"engineer": "worker", "orchestrator": "orchestrator"}
            run.j.guard = lambda: {"grant_revision": 1, "grant": {"actions": ["message", "tick"], "models": ["luna-medium"]}}
            run.j.call = lambda *args: {}
            run.write = lambda *args, **kwargs: None
            run.persist()
            heartbeat = run.heartbeat
            observed = []
            def checked_heartbeat():
                heartbeat()
                state = json.loads(run.file.read_text(encoding="utf-8"))
                observed.append(state["pending"])
                release.set()
            run.heartbeat = checked_heartbeat
            self.assertEqual(run.turn("turn-worker", "engineer", "synthetic"), "worker result")
            self.assertEqual(observed, [["turn-worker"]])
            self.assertEqual(run.s["pending"], [])

    def test_legacy_scalar_and_invalid_pending_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            run = runtime.Runtime(path, path, "unused", None, 0.1, 1)
            run.setup("Goal")
            for pending, message in [("turn-old", "turn-old"), (["a", "b"], "a, b"),
                                     ({"a": True}, "invalid pending")]:
                run.s["pending"] = pending
                run.persist()
                resumed = runtime.Runtime(path, path, "unused", None, 0.1, 1)
                with self.assertRaisesRegex(RuntimeError, message):
                    resumed.setup(None)
            del run.s["pending"]
            run.persist()
            with self.assertRaisesRegex(RuntimeError, "missing pending"):
                runtime.Runtime(path, path, "unused", None, 0.1, 1).setup(None)


class OwnershipTests(unittest.TestCase):
    def test_parallel_requires_human_and_revalidation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cwd, root = base / "repo", base / "owners"
            (cwd / ".git").mkdir(parents=True)
            nested = cwd / "src"
            nested.mkdir()
            first = runtime.Ownership(cwd, base / "journal1", "first", root)
            second = runtime.Ownership(nested, base / "journal2", "second", root)
            third = runtime.Ownership(cwd, base / "journal3", "third", root)
            self.assertEqual(first.path, second.path)
            first.acquire()
            first.set_thread("thread-one")
            with self.assertRaisesRegex(RuntimeError, "active Orchestrator"):
                second.acquire()
            with self.assertRaisesRegex(RuntimeError, "stale"):
                second.acquire("old", "goal")
            denied = SimpleNamespace(confirm_parallel=lambda *args: False)
            with patch.dict(sys.modules, {"swarm_confirmation": denied}):
                with self.assertRaisesRegex(RuntimeError, "denied"):
                    second.acquire("first", "goal")
            with patch.dict(sys.modules, {"swarm_confirmation": None}):
                with self.assertRaisesRegex(RuntimeError, "unavailable"):
                    second.acquire("first", "goal")
            calls = []
            def confirm(*args):
                calls.append(args)
                return True
            with patch.dict(sys.modules, {"swarm_confirmation": SimpleNamespace(confirm_parallel=confirm)}):
                second.acquire("first", "goal")
            self.assertEqual(len(calls), 1)
            second.set_thread("thread-two")
            self.assertNotEqual(first.check()["orchestrator_thread"], second.check()["orchestrator_thread"])
            with self.assertRaisesRegex(RuntimeError, "two Swarms"):
                third.acquire("second", "goal")
            second.acquire()
            first.release()
            self.assertEqual(second.check()["approved_with"], "first")
            second.release()
            third.acquire()
            third.release()

    def test_approval_cannot_outlive_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            first = runtime.Ownership(base, base / "j1", "first", base / "owners")
            second = runtime.Ownership(base, base / "j2", "second", base / "owners")
            first.acquire()
            def confirm(*args):
                first.release()
                return True
            with patch.dict(sys.modules, {"swarm_confirmation": SimpleNamespace(confirm_parallel=confirm)}):
                with self.assertRaisesRegex(RuntimeError, "changed"):
                    second.acquire("first", "goal")

    def test_process_contention_and_crash_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cwd = base / "project"
            cwd.mkdir()
            child = """
import importlib.util, os, sys
from pathlib import Path
script, cwd, journal, root, run, marker, mode = sys.argv[1:]
spec = importlib.util.spec_from_file_location("runtime", script)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
try:
    with mod.locked(Path(journal)):
        owner = mod.Ownership(cwd, journal, run, root)
        owner.acquire()
        owner.set_thread("thread-" + run)
        Path(marker).write_text("provisioned")
        if mode == "hold":
            print("READY", flush=True)
            sys.stdin.readline()
            os._exit(0)
        owner.release()
except RuntimeError as exc:
    print(str(exc), flush=True)
    sys.exit(3)
"""
            j1, j2 = base / "j1", base / "j2"
            j1.mkdir()
            j2.mkdir()
            def command(journal, run, marker, mode):
                return [sys.executable, "-c", child, str(SCRIPT), str(cwd), str(journal),
                        str(base / "owners"), run, str(base / marker), mode]
            p = subprocess.Popen(command(j1, "first", "first-marker", "hold"),
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            try:
                self.assertEqual(p.stdout.readline().strip(), "READY")
                loser = subprocess.run(command(j2, "second", "second-marker", "once"),
                                       capture_output=True, text=True, timeout=10)
                self.assertEqual(loser.returncode, 3, loser.stdout + loser.stderr)
                self.assertFalse((base / "second-marker").exists())
                p.stdin.write("exit\n")
                p.stdin.flush()
                self.assertEqual(p.wait(timeout=10), 0)
            finally:
                if p.poll() is None:
                    p.kill()
                p.communicate()
            resumed = subprocess.run(command(j1, "first", "resume-marker", "once"),
                                     capture_output=True, text=True, timeout=10)
            self.assertEqual(resumed.returncode, 0, resumed.stdout + resumed.stderr)
            next_run = subprocess.run(command(j2, "second", "second-marker", "once"),
                                      capture_output=True, text=True, timeout=10)
            self.assertEqual(next_run.returncode, 0, next_run.stdout + next_run.stderr)

    def test_independent_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            a, b = base / "a", base / "b"
            a.mkdir()
            b.mkdir()
            first = runtime.Ownership(a, base / "j1", "first", base / "owners")
            second = runtime.Ownership(b, base / "j2", "second", base / "owners")
            first.acquire()
            second.acquire()
            first.release()
            second.release()



@unittest.skipUnless(os.environ.get("AMP_SWARM_TEST_BIN"), "set AMP_SWARM_TEST_BIN to test real journal")
class JournalTests(unittest.TestCase):
    def test_rework_heartbeat_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            host, supervisor = FakeHost(fail_first=True, slow=True), FakeHost()
            run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 0.1, 3, supervisor)
            run.setup("Prevent early reactivation")
            result = run.run()
            self.assertTrue(result["report"]["summary"]["complete"])
            self.assertEqual(len(host.starts) + len(supervisor.starts), 3)
            self.assertEqual(run.s["round"], 2)
            assignment = next(p for _, p in host.turns if 'Return {"proposal"' in p)
            self.assertIn("Orchestrator plan: Review the current assignment", assignment)
            self.assertGreaterEqual(result["heartbeats"], 5)
            self.assertEqual(run.j.call("inbox", {"actor": "qa"}), {})
            turns = len(host.turns) + len(supervisor.turns)
            resumed = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], host, 0.1, 3, supervisor)
            resumed.setup(None)
            self.assertEqual(resumed.run(), result)
            self.assertEqual(len(host.turns) + len(supervisor.turns), turns)

    def test_completed_run_releases_only_matching_ownership(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project, cwd = base / "journal", base / "repo"
            project.mkdir()
            cwd.mkdir()
            host = FakeHost()
            run = runtime.Runtime(project, cwd, os.environ["AMP_SWARM_TEST_BIN"], host, 0.1, 3)
            run.setup("Goal")
            owner = runtime.Ownership(cwd, project, run.s["id"], base / "owners")
            owner.acquire()
            run.owner = owner
            result = run.run()
            self.assertTrue(result["report"]["summary"]["complete"])
            self.assertEqual(owner.check()["orchestrator_thread"], result["threads"]["orchestrator"])
            owner.release()
            other = runtime.Ownership(cwd, base / "other", "other", base / "owners")
            other.acquire()
            with self.assertRaisesRegex(RuntimeError, "ownership"):
                owner.release()
            other.release()

    def test_uncertain_action_stops_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], FakeHost(), 0, 3)
            run.setup("Goal")
            def fail():
                raise RuntimeError("connection lost")
            with self.assertRaises(RuntimeError):
                run.external("start-orchestrator", fail, guarded=False)
            resumed = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], FakeHost(), 0, 3)
            with self.assertRaisesRegex(RuntimeError, "uncertain"):
                resumed.setup(None)

    def test_existing_journal_refuses_provisioning(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            journal = path / ".amp/swarm"
            journal.mkdir(parents=True)
            (journal / "existing").write_text("x", encoding="utf-8")
            run = runtime.Runtime(path, path, os.environ["AMP_SWARM_TEST_BIN"], FakeHost(), 0, 3)
            with self.assertRaisesRegex(RuntimeError, "existing Swarm"):
                run.setup("Goal")


if __name__ == "__main__":
    unittest.main()
