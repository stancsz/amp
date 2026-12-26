import tempfile
import unittest
from pathlib import Path

from harness import AdvisorBudget, replay, run


class HarnessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.oracle = lambda data: data == b"correct"

    def test_pair_and_replay(self):
        solo = run(self.root, "task", "solo", lambda n, r: (b"wrong", 1), self.oracle)
        amp = run(self.root, "task", "amp", lambda n, r: (b"correct", 2), self.oracle)
        self.assertEqual((solo["state"], len(solo["attempts"])), ("rejected", 3))
        self.assertEqual(amp["state"], "accepted")
        self.assertEqual(replay(self.root / "task/amp", self.oracle), amp)
        (self.root / "task/amp/attempt-1.bin").write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            replay(self.root / "task/amp", self.oracle)

    def test_false_claim_and_missing_artifact(self):
        state = run(self.root, "missing", "solo", lambda n, r: (None, 1), self.oracle)
        self.assertEqual(state["state"], "quarantined")

    def test_budget_and_receipts(self):
        for i, usage in enumerate((None, 101, -1)):
            state = run(self.root, f"bad{i}", "amp", lambda n, r: (b"correct", usage), self.oracle)
            self.assertEqual(state["state"], "quarantined")
        state = run(self.root, "exact", "amp", lambda n, r: (b"wrong", r), self.oracle)
        self.assertEqual(state["state"], "budget-exhausted")

    def test_faults_do_not_redispatch(self):
        for i, error in enumerate((TimeoutError, ConnectionError, ValueError, KeyboardInterrupt)):
            calls = []
            def fail(n, remaining):
                calls.append(n)
                raise error()
            try:
                run(self.root, f"fault{i}", "amp", fail, self.oracle)
            except KeyboardInterrupt:
                pass
            state = run(self.root, f"fault{i}", "amp", fail, self.oracle)
            self.assertEqual(state["state"], "quarantined")
            self.assertEqual(calls, [1])

    def test_empty_then_good_requires_all_artifacts(self):
        state = run(self.root, "empty", "amp",
                    lambda n, r: (b"" if n == 1 else b"correct", 1), self.oracle)
        self.assertEqual(state["state"], "accepted")
        directory = self.root / "empty/amp"
        (directory / "attempt-1.bin").unlink()
        with self.assertRaises(FileNotFoundError):
            replay(directory, self.oracle)

    def test_missing_and_malformed(self):
        for i, response in enumerate(((None, 1), ("", 1), None)):
            state = run(self.root, f"mal{i}", "amp", lambda n, r: response, lambda data: True)
            self.assertEqual(state["state"], "quarantined")

    def test_crash_after_artifact(self):
        calls = []
        def provider(n, r):
            calls.append(n)
            return b"correct", 1
        def crash(data):
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            run(self.root, "crash", "amp", provider, crash)
        self.assertTrue((self.root / "crash/amp/attempt-1.bin").exists())
        state = run(self.root, "crash", "amp", provider, self.oracle)
        self.assertEqual(state["state"], "quarantined")
        self.assertEqual(calls, [1])

    def test_advisor_guard(self):
        solo = AdvisorBudget("solo", 10, 2)
        with self.assertRaises(ValueError):
            solo.reserve(1)
        amp = AdvisorBudget("amp", 10, 2)
        amp.reserve(6)
        with self.assertRaises(ValueError):
            amp.reserve(5)
        amp.reconcile(6, 4)
        amp.reserve(6)
        with self.assertRaises(ValueError):
            amp.reconcile(6, None)
        with self.assertRaises(ValueError):
            amp.reserve(1)

    def test_reuse_terminal_and_config(self):
        calls = []
        def good(n, r):
            calls.append(n)
            return b"correct", 1
        run(self.root, "task", "solo", good, self.oracle)
        run(self.root, "task", "solo", good, self.oracle)
        self.assertEqual(calls, [1])
        with self.assertRaises(ValueError):
            run(self.root, "task", "solo", good, self.oracle, cap=2)


if __name__ == "__main__":
    unittest.main()
