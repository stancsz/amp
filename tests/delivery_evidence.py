import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
decide = runpy.run_path(str(ROOT / "skills/amp/scripts/delivery_gate.py"))["decide"]
local_file = decide.__globals__["local_file"]


class DeliveryEvidence(unittest.TestCase):
    def receipt(self, root, outcome, state, **extra):
        path = Path(root) / "receipt.json"
        result = dict(input="missing", running="alive", permission="denied", exhausted="routes_exhausted")[state]
        if extra.get("observation") == "allowed":
            result = "allowed"
        path.write_text(json.dumps(dict(outcome=outcome, state=state, result=result,
                                        source="fixture tool receipt", **extra)), encoding="utf8")
        return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    def report(self, row, ready=False):
        if "receipt" in row:
            row.setdefault("current", True)
        rows = dict(task=row)
        if ready:
            rows["other"] = dict(state="ready", authorized=True, next="run test")
        return dict(required=list(rows), outcomes=rows)

    def test_unsubstantiated_and_stale(self):
        row = dict(state="input", evidence="device missing", unlock="attach device")
        self.assertEqual(decide(self.report(row))[0], "REASSESS")
        with tempfile.TemporaryDirectory() as root:
            row["receipt"] = self.receipt(root, "different", "input", observation="device absent")
            self.assertEqual(decide(self.report(row))[0], "REASSESS")
            row["receipt"] = self.receipt(root, "task", "input", observation="device missing")
            self.assertEqual(decide(self.report(row))[0], "HOLD")
            row["current"] = False
            self.assertEqual(decide(self.report(row))[0], "REASSESS")
            row["current"] = True
            Path(row["receipt"]["path"]).write_text("changed", encoding="utf8")
            self.assertEqual(decide(self.report(row))[0], "REASSESS")

    def test_mixed_and_running(self):
        row = dict(state="running", evidence="job alive", unlock="check job")
        decision, details = decide(self.report(row, ready=True))
        self.assertEqual(decision, "CONTINUE")
        self.assertIn(["other", "run test"], details)
        with tempfile.TemporaryDirectory() as root:
            row["receipt"] = self.receipt(root, "task", "running", observation="job alive", checkpoint="job-1")
            self.assertEqual(decide(self.report(row))[0], "HOLD")

    def test_boundaries(self):
        self.assertEqual(decide(dict(stop=True))[0], "STOP")
        with tempfile.TemporaryDirectory() as root:
            row = dict(state="permission", evidence="denied", unlock="grant",
                       receipt=self.receipt(root, "task", "permission", observation="denied"))
            self.assertEqual(decide(self.report(row))[0], "HOLD")
            row["authorized"] = True
            self.assertEqual(decide(self.report(row))[0], "REASSESS")
            del row["authorized"]
            row["receipt"] = self.receipt(root, "task", "permission", observation="allowed")
            self.assertEqual(decide(self.report(row))[0], "REASSESS")
            row = dict(state="exhausted", evidence="failed", unlock="new input", routes=["A", "B"],
                       receipt=self.receipt(root, "task", "exhausted", observation="failed", routes=["A", "B"]))
            self.assertEqual(decide(self.report(row))[0], "HOLD")
            row["routes"] = ["A", "a"]
            with self.assertRaises(ValueError):
                decide(self.report(row))

    def test_non_object_and_network_receipts(self):
        self.assertFalse(local_file(Path(r"\\server\share\receipt.json")))
        self.assertFalse(local_file(Path(r"\\.\PhysicalDrive0")))
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "receipt.json"
            path.write_text("[]", encoding="utf8")
            row = dict(state="permission", evidence="denied", unlock="grant",
                       receipt=dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            self.assertEqual(decide(self.report(row))[0], "REASSESS")

    def test_verified_attestation_and_receipt(self):
        row = dict(state="verified", evidence="passed", current=True)
        self.assertEqual(decide(self.report(row))[0], "COMPLETE")
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "verified.json"
            value = dict(outcome="task", state="verified", result="passed",
                         observation="passed", source="test fixture")
            path.write_text(json.dumps(value), encoding="utf8")
            row["receipt"] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(decide(self.report(row))[0], "COMPLETE")
            row["current"] = False
            self.assertEqual(decide(self.report(row))[0], "REASSESS")
            row["current"] = True
            path.write_text("{}", encoding="utf8")
            self.assertEqual(decide(self.report(row))[0], "REASSESS")


if __name__ == "__main__":
    unittest.main()


if __name__ == "__main__":
    unittest.main()
