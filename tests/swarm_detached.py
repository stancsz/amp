"""Offline subprocess tests for detached Swarm lifecycle."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/amp/scripts"
sys.path.insert(0, str(SCRIPTS))
import swarm_detached as detached
from swarm_runtime import locked
from swarm_confirmation import approval_proposal, verify_approval, _receipt


class DetachedTests(unittest.TestCase):
    def test_approval_continuation_binds_identity_and_rejects_new_user(self):
        with tempfile.TemporaryDirectory() as directory:
            scope = (directory, directory, "goal")
            proposal = approval_proposal(*scope, detached=True)
            items = [{"type": "agentMessage", "id": "a", "text": proposal},
                     {"type": "userMessage", "id": "u", "content": [{"type": "text", "text": "approve"}]}]
            thread = {"id": "thread", "cwd": directory, "turns": [{"id": "turn", "items": items}]}
            self.assertTrue(verify_approval(thread, "thread", *scope, detached=True))
            receipt = _receipt(thread, 2)
            items.append({"type": "agentMessage", "id": "final", "text": "Started"})
            self.assertFalse(verify_approval(thread, "thread", *scope, detached=True))
            self.assertTrue(verify_approval(thread, "thread", *scope, detached=True, continuation=receipt))
            items[1]["id"] = "replacement"
            self.assertFalse(verify_approval(thread, "thread", *scope, detached=True, continuation=receipt))
            items[1]["id"] = "u"
            items.append({"type": "userMessage", "id": "stop", "content": [{"type": "text", "text": "stop"}]})
            self.assertFalse(verify_approval(thread, "thread", *scope, detached=True, continuation=receipt))

    def test_child_survives_launcher_and_stops_cooperatively(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            driver = project / "fake.py"
            driver.write_text('''import sys, time, os
from pathlib import Path
sys.path.insert(0, %r)
import swarm_detached as d
from swarm_runtime import locked
p = Path(sys.argv[1])
with d.lifetime(p, sys.argv[-1], locked) as run:
    d.update(run, "running", pid=os.getpid())
    while not (run / "stop").exists() and not (run / "crash").exists():
        time.sleep(.05)
    if (run / "crash").exists(): os._exit(9)
    d.update(run, "stopped")
''' % str(SCRIPTS), encoding="utf-8")
            launcher = "import sys; from pathlib import Path; sys.path.insert(0, %r); import swarm_detached as d; from swarm_runtime import locked; d.launch(Path(%r), [%r, %r], locked)" % (str(SCRIPTS), directory, str(driver), directory)
            subprocess.run([sys.executable, "-B", "-c", launcher], check=True, capture_output=True)
            status = detached.inspect(project, locked)
            self.assertEqual(status["state"], "running")
            self.assertTrue(detached.stop(project, locked)["stop_requested"])
            deadline = time.monotonic() + 10
            while detached.inspect(project, locked)["state"] == "running" and time.monotonic() < deadline:
                time.sleep(.05)
            self.assertEqual(detached.inspect(project, locked)["state"], "stopped")
            subprocess.run([sys.executable, "-B", "-c", launcher], check=True, capture_output=True)
            run = detached.current(project)
            (run / "crash").touch()
            deadline = time.monotonic() + 10
            while detached.inspect(project, locked)["state"] == "running" and time.monotonic() < deadline:
                time.sleep(.05)
            self.assertEqual(detached.inspect(project, locked)["state"], "interrupted")


if __name__ == "__main__":
    unittest.main()
