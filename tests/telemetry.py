"""Each call starts a fresh offline AMP process with isolated storage."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest


class Telemetry(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "private data" / "telemetry.sqlite3"
        self.project = self.root / "project"
        self.other = self.root / "other"
        for folder in (self.project, self.other):
            (folder / ".git").mkdir(parents=True)
        self.data = dict(topic="search", outcome="success", evidence="18 queries passed",
                         learning="Include O'Brien’s archived notes.")

    def cli(self, *args, data=None, cwd=None, disabled=False, reject=False):
        env = dict(os.environ, AMP_TELEMETRY_DIR=str(self.db.parent),
                   AMP_TELEMETRY="off" if disabled else "on")
        result = subprocess.run([os.environ["AMP_BIN"], *args], cwd=cwd or self.project,
                                env=env, capture_output=True, input=json.dumps(data).encode(),
                                timeout=10)
        self.assertEqual(result.returncode == 0, not reject, result.stdout)
        return json.loads(result.stdout)

    def record(self, **changes):
        return self.cli("telemetry", "record", "-", data=self.data | changes)["recorded"]

    def test_cross_session_scope_and_forget(self):
        key = str(self.record())
        child = self.project / "src"
        child.mkdir()
        row, = self.cli("learnings", cwd=child)
        self.assertEqual(row["learning"], self.data["learning"])
        self.assertEqual(row["id"], key)
        self.assertTrue(row["utc"])
        self.assertEqual(self.cli("learnings", cwd=self.other), [])
        self.assertEqual(self.cli("telemetry", "forget", key, cwd=self.other)["removed"], 0)
        self.assertEqual(self.cli("telemetry", "history", "search"), [row])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
        db.close()
        self.assertEqual(self.cli("telemetry", "forget", key)["removed"], 1)
        self.assertEqual(self.cli("learnings"), [])

    def test_revise_and_suspend(self):
        self.record()
        self.record(topic="index")
        self.record(outcome="failure", evidence="Archived records missed", learning="Rebuild index.")
        row, = self.cli("learnings", "search")
        self.assertEqual(row["learning"], "Rebuild index.")
        self.record(outcome="inconclusive", evidence="Tests skipped", learning="")
        self.assertEqual(self.cli("learnings", "search"), [])
        self.assertEqual(len(self.cli("learnings")), 1)
        self.assertEqual(len(self.cli("telemetry", "history", "search")), 3)

    def test_disabled_and_invalid(self):
        for changes in (dict(topic="../"), dict(outcome="maybe"), dict(evidence=" "),
                        dict(outcome="inconclusive"), dict(raw_prompt="redacted"),
                        dict(learning="x" * 513)):
            self.cli("telemetry", "record", "-", data=self.data | changes, reject=True)
        self.cli("learnings", disabled=True, reject=True)
        self.cli("telemetry", "record", "-", data=self.data, disabled=True, reject=True)
        self.assertFalse(self.db.exists())


if __name__ == "__main__":
    unittest.main()
