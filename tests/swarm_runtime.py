"""Runtime integration checks. Set AMP_SWARM_TEST_BIN to an offline-built amp binary."""
import importlib.util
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
