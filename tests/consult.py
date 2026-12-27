"""Offline replay of the reload incident. No provider or user session required."""
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/amp/scripts"))
import consult

PACKET = b'{"schema_version":1,"operation":"ask","goal":"For natural first-person reload hands, should we continue local finger tuning or investigate a shared deformation stage? Challenge both options and propose one reversible test with predictions, a control and an inconclusive outcome.","evidence":["A relaxation cap change from 0.48 to 0.72 cm made no visible difference at gameplay size. Wrist and several fingers look wrong. Native skin separates fingers but loses magazine contact. Fitted skin maintains contact but bunches fingers. Exact cause unknown."],"constraints":["Keep camera, time, pose, magazine and solver inputs fixed. No depth inference from a single view."],"payload":{}}'
DIGEST = "123456789abcdef0" * 4


class Replay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.marker = Path(tmp.name) / "consultation.01.once"
        self.marker.with_name("SCRATCH.md").touch()
        self.calls = []
        self.digest = DIGEST
        self.reject = False

    def cli(self, args, data=None):
        self.calls.append((args, data))
        body = dict(model=consult.MODEL, provider="codex", effort="medium", operation="ask", valid=True, review_sha256=self.digest)
        if args[0] == "run":
            self.assertEqual(args[args.index("--review-sha256")+1], DIGEST)
            self.assertEqual(args[3:args.index("--review-sha256")], self.calls[-2][0][2:])
            self.assertEqual(self.calls[-2][1], data)
            receipt = dict(receipt_id="test", synthetic=False, operation="ask",
                           profile=dict(model=consult.MODEL, effort="medium"), provider="codex",
                           served_model=consult.MODEL, dispatch_count=1, outcome="completed")
            if self.reject:
                receipt.update(dispatch_count=0, outcome="rejected", provider=None, served_model=None)
            else:
                self.marker.write_text("test")
            Path(args[args.index("--receipt-file")+1]).write_text(json.dumps(receipt))
            body = dict(receipt=receipt, receipt_id="test", receipt_write_failed=False,
                        status=receipt["outcome"], operation="ask",
                        code="review_mismatch" if self.reject else None,
                        contribution=dict(type="insight", text="Compare fixed-pose outputs"))
            self.body = body
        return SimpleNamespace(stdout=json.dumps(body), returncode=int(self.reject and args[0]=="run"))

    def ask(self):
        return consult.consult(PACKET, self.marker, ["control.png", "test.png"], "journal", self.cli)

    def test_escalation(self):
        self.assertFalse(consult.triggers(1, 14, 1, False, False))
        for inputs in [(2,0,1,False,False), (0,15,0,False,False), (0,0,2,False,False),
                       (1,0,1,True,False), (0,0,2,False,True)]:
            self.assertTrue(consult.triggers(*inputs))

    @unittest.skipUnless(os.environ.get("AMP_BIN"), "run starters for CLI validation")
    def test_real_validation_offline(self):
        reviews = []

        def local(args, data=None):
            if args[0] == "validate":
                result = subprocess.run([os.environ["AMP_BIN"], *args], input=data,
                                        stdout=subprocess.PIPE, check=True)
                reviews.append(json.loads(result.stdout)["review_sha256"])
                return result
            if args[0] == "run":
                self.assertEqual(args[args.index("--review-sha256")+1], reviews[0])
                self.assertEqual(len(reviews[0]), 64)
                raise StopIteration  # intercept before dispatch
            return self.cli(args, data)

        with self.assertRaises(StopIteration):
            consult.consult(PACKET, self.marker, [], None, local)
        self.assertFalse(self.marker.exists())

    def test_reload(self):
        self.assertIn("shared cause", consult.triggers(1, 0, 3, True, False))
        self.assertIn("advice", self.ask())
        self.assertIn("--journal", self.calls[-1][0])
        with self.assertRaises(ValueError):
            self.ask()
        self.assertEqual(len(self.calls), 3)

    def test_truncated_review_never_runs(self):
        self.digest = DIGEST[:-1]
        with self.assertRaises(ValueError):
            self.ask()
        self.assertEqual([a[0] for a, _ in self.calls], ["config", "validate"])

    def test_zero_dispatch_requires_explicit_revalidation(self):
        self.reject = True
        self.assertEqual(self.ask()["state"], "inspect-and-revalidate")
        self.assertEqual(len(self.calls), 3)
        conflict = self.marker.with_name("conflict.once")
        conflict.touch()
        self.assertEqual(consult.check_receipt(self.body, self.body["receipt"], conflict, 1), "unknown")
        self.reject = False
        self.assertIn("advice", self.ask())
        self.assertEqual(len(self.calls), 6)

    def test_legacy_intent(self):
        self.marker.with_name("consultation.once").touch()
        with self.assertRaises(ValueError):
            self.ask()
        self.assertFalse(self.calls)

    def test_wrong_marker(self):
        self.ask()
        self.marker.write_text("other")
        self.assertEqual(consult.check_receipt(self.body, self.body["receipt"], self.marker, 0), "unknown")

    def test_timeout_spent(self):
        self.ask()
        receipt = dict(self.body["receipt"], served_model=None, outcome="incomplete")
        result = dict(self.body, receipt=receipt, status="incomplete", contribution=None)
        self.assertEqual(consult.check_receipt(result, receipt, self.marker, 1), "spent")

    def test_false_success(self):
        self.ask()
        for update in [dict(synthetic=True), dict(dispatch_count=0), dict(dispatch_count=2),
                       dict(served_model=None), dict(provider="fake"), dict(outcome="incomplete")]:
            receipt = dict(self.body["receipt"], **update)
            state = consult.check_receipt(dict(self.body, receipt=receipt), receipt, self.marker, 0)
            self.assertNotEqual(state, "advice-pending-verification")
        for change in [dict(receipt_write_failed=True), dict(contribution=None), dict(receipt_id="wrong")]:
            state = consult.check_receipt(dict(self.body, **change), self.body["receipt"], self.marker, 0)
            self.assertNotEqual(state, "advice-pending-verification")


if __name__ == "__main__":
    unittest.main()
