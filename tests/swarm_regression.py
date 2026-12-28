"""Regression coverage for durable Swarm state and real journal handoffs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/amp/scripts"))
import swarm_runtime as runtime
SCRIPT = Path(runtime.__file__)
DEFAULT_BIN = Path(__file__).resolve().parents[1] / "target/debug" / ("amp.exe" if os.name == "nt" else "amp")
if "AMP_SWARM_TEST_BIN" not in os.environ and DEFAULT_BIN.is_file():
    os.environ["AMP_SWARM_TEST_BIN"] = str(DEFAULT_BIN)
class PendingTests(unittest.TestCase):
    def test_crash_in_timed_heartbeat_preserves_both_actions(self):
        child = """
import os, sys, threading
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
from swarm_runtime import Runtime
class Worker:
    completed_checks = {}
    def close(self): pass
    def turn(self, thread, prompt):
        threading.Event().wait()
class Orchestrator:
    completed_checks = {}
    def close(self): pass
    def turn(self, thread, prompt):
        os._exit(77)
path = Path(sys.argv[2])
run = Runtime(path, path, "unused", Worker(), 0.1, 1, Orchestrator())
run.setup("Crash probe")
run.s["checks"] = [[sys.executable, "-c", "pass"]]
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
            completed_checks = {}
            def close(self): pass
            def turn(self, thread, prompt):
                if not release.wait(5):
                    raise RuntimeError("heartbeat did not complete")
                return "worker result"
        class Orchestrator:
            completed_checks = {}
            def close(self): pass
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
            run.s["checks"] = [[sys.executable, "-c", "pass"]]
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
    def test_parallel_requires_matching_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = runtime.Ownership(root, root / "j1", "first", root / "owners")
            second = runtime.Ownership(root, root / "j2", "second", root / "owners")
            first.acquire()
            with self.assertRaisesRegex(RuntimeError, "active Orchestrator"):
                second.acquire()
            with self.assertRaisesRegex(RuntimeError, "stale"):
                second.acquire("wrong")
            second.acquire("first")
            self.assertEqual(second.check()["approved_with"], "first")
            first.release()
            second.release()

    def test_process_contention_and_crash_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cwd = base / "project"
            cwd.mkdir()
            child = """
import importlib.util, os, sys
from pathlib import Path
script, cwd, journal, root, run, marker, mode = sys.argv[1:]
sys.path.insert(0, str(Path(script).parent))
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


@unittest.skipUnless(os.environ.get("AMP_SWARM_TEST_BIN"), "set AMP_SWARM_TEST_BIN")
class JournalFlow(unittest.TestCase):
    def test_real_journal_requires_acknowledged_review(self):
        class Host:
            def __init__(self, root):
                self.root = root
                self.completed_checks = {}
            def start(self, title):
                return title
            def turn(self, thread, prompt):
                self.completed_checks[thread] = ["python check"]
                if "Acknowledge the report only" in prompt:
                    return '{"summary":"acknowledged"}'
                if "implemented changes, paths" in prompt:
                    (self.root / "result.txt").write_text("fixed")
                    return '{"proposal":"result.txt fixed"}'
                if "Independently inspect the actual workspace changes" in prompt:
                    return '{"passed":true,"evidence":"result.txt contains fixed"}'
                return '{"summary":"continue"}'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            host = Host(root)
            run = runtime.Runtime(root, root, os.environ["AMP_SWARM_TEST_BIN"], host, 300, 2)
            run.checks = [[sys.executable, "-c", "from pathlib import Path; assert Path('result.txt').read_text() == 'fixed'"]]
            run.setup("Fix result")
            run.s["delivery_thread"] = "origin"
            owner = runtime.Ownership(root, root, run.s["id"], root / ".amp/owners")
            owner.acquire()
            run.owner = owner
            result = run.run()
            self.assertEqual(run.s["phase"], "await_delivery")
            import swarm_detached as detached
            token = "a" * 32
            receipt = detached.root(root) / token
            receipt.mkdir(parents=True)
            detached.write(detached.root(root) / "current.json", {"id": token})
            detached.update(receipt, "awaiting_delivery")
            report = run.s["delivery_report"]
            thread = {"id": "origin", "cwd": str(root), "turns": []}
            host_reader = MagicMock()
            host_reader.__enter__.return_value.read_thread.return_value = thread
            with patch("swarm_codex.Codex", return_value=host_reader), patch.object(runtime, "Ownership", return_value=owner):
                with self.assertRaisesRegex(RuntimeError, "matching verified report"):
                    runtime.confirm_delivery(root, os.environ["AMP_SWARM_TEST_BIN"])
                owner.check()
                thread["turns"] = [{"items": [{"type": "agentMessage", "phase": "commentary", "text": report}]}]
                self.assertEqual(runtime.confirm_delivery(root, os.environ["AMP_SWARM_TEST_BIN"]), 0)
            self.assertEqual(detached.inspect(root, runtime.locked)["state"], "completed")
            with self.assertRaisesRegex(RuntimeError, "ownership"):
                owner.check()
            self.assertTrue(result["report"]["summary"]["complete"])
            message = result["report"]["summary"]["messages"]["r1-feedback"]
            self.assertEqual(message["status"], "acknowledged")
            self.assertEqual(message["revision"], 1)
            self.assertEqual(message["task"], "review")
            resumed = runtime.Runtime(root, root, os.environ["AMP_SWARM_TEST_BIN"], host, 300, 2)
            resumed.setup(None)
            self.assertEqual(resumed.run(), result)

if __name__ == "__main__":
    unittest.main()
