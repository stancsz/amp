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

PACKET = json.dumps(dict(schema_version=1, operation="ask",
    goal="Objective: Natural first-person reload hands at gameplay size.\n"
         "Proposed approach: Investigate the shared deformation stage before further finger tuning.\n"
         "Unresolved question: Does shared deformation cause the wrist and finger errors?",
    evidence=["A relaxation cap change from 0.48 to 0.72 cm made no visible difference at gameplay size. Native skin separates fingers but loses magazine contact. Fitted skin maintains contact but bunches fingers."],
    constraints=["Keep camera, time, pose, magazine and solver inputs fixed. No depth inference from a single view."],
    payload={})).encode()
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
        self.insufficient = False
        self.model = consult.MODEL
        self.effort = "medium"
        self.provider = "codex"

    def cli(self, args, data=None):
        self.calls.append((args, data))
        body = dict(model=self.model, provider=self.provider, effort=self.effort, operation="ask", valid=True, review_sha256=self.digest)
        if args[0] == "config":
            body.update(provider_enabled=True)
        if args[0] == "run":
            self.assertEqual(args[args.index("--review-sha256")+1], DIGEST)
            self.assertEqual(args[3:args.index("--review-sha256")], self.calls[-2][0][2:])
            self.assertEqual(self.calls[-2][1], data)
            receipt = dict(receipt_id="test", synthetic=False, operation="ask",
                           profile=dict(model=self.model, effort=self.effort), provider=self.provider,
                           served_model=self.model, dispatch_count=1, outcome="completed",
                           input_tokens=21, output_tokens=9, reasoning_tokens=4, cached_tokens=2,
                           request_metrics=dict(evidence_count=1, constraints_count=1,
                                                attachment_count=0, request_size_bytes=500))
            if self.insufficient:
                receipt.update(outcome="insufficient")
            if self.reject:
                receipt.update(dispatch_count=0, outcome="rejected", provider=None, served_model=None)
            else:
                self.marker.write_text("test")
            Path(args[args.index("--receipt-file")+1]).write_text(json.dumps(receipt))
            body = dict(receipt=receipt, receipt_id="test", receipt_write_failed=False,
                        status=receipt["outcome"], operation="ask",
                        code="review_mismatch" if self.reject else None,
                        contribution=None if self.insufficient else dict(type="insight", text="Compare fixed-pose outputs"))
            self.body = body
        return SimpleNamespace(stdout=json.dumps(body), returncode=(
            (4 if self.reject else 2 if self.insufficient else 0) if args[0] == "run" else 0))

    def ask(self):
        return consult.consult(PACKET, self.marker, ["control.png", "test.png"], "journal", self.cli)

    def test_pqg_rejects_incomplete_packets_before_staging(self):
        from unittest.mock import patch
        import product_quality
        good = json.loads(PACKET)
        cases = [dict(good, goal="Evaluate only the bound PQG product criterion and supplied evidence."),
                 dict(good, evidence=[]), dict(good, constraints=["TODO"])]
        with patch.object(product_quality, "validate_question") as validate, patch.object(
                product_quality, "stage_consultation", side_effect=ValueError("stage reached")) as stage:
            for packet in cases:
                report = consult.consult(json.dumps(packet).encode(), self.marker, [], None,
                    lambda *args: self.fail("CLI called"), pqg=dict(candidate="test", scratch="test", root="test", slot=1))
                self.assertEqual(report["state"], "insufficient")
                self.assertEqual(report["dispatch_count"], 0)
            validate.assert_not_called()
            stage.assert_not_called()
            self.assertFalse(self.marker.exists())
            with self.assertRaises((TypeError, ValueError)):
                consult.consult(PACKET, self.marker, [], None,
                    lambda *args: self.fail("CLI called"), pqg=dict(candidate="test", scratch="test", root="test", slot=1))
            validate.assert_called_once()
            stage.assert_called_once()

    def test_context_preflight_blocks_before_cli_for_both_tiers(self):
        base = json.loads(PACKET)
        objective = "Natural first-person reload hands at gameplay size."
        cases = [
            dict(goal="What should we do?"),
            dict(goal="Objective: TBD\nProposed approach: N/A\nUnresolved question: ?"),
            dict(goal=f"Objective: {objective}\nProposed approach: {objective}\nUnresolved question: Why?"),
            dict(evidence=[]),
            dict(evidence=["unknown"]),
            dict(evidence=[objective]),
            dict(constraints=[]),
            dict(constraints=["TBD"]),
            dict(constraints=base["evidence"]),
        ]
        for tier in ("routine", "strong"):
            for change in cases:
                with self.subTest(tier=tier, change=change):
                    report = consult.consult(json.dumps(dict(base, **change)).encode(), self.marker, [], None,
                                             lambda *args: self.fail("preflight invoked CLI"), tier)
                    self.assertEqual(report["state"], "insufficient")
                    self.assertEqual(report["dispatch_count"], 0)
                    self.assertTrue(report["issues"])
                    self.assertFalse(self.marker.exists())

    def test_unicode_and_uncertain_evidence_are_valid(self):
        packet = json.loads(PACKET)
        packet["goal"] = ("Objective: Vérifier la prise du chargeur.\n"
                          "Proposed approach: Comparer les images.\n"
                          "Unresolved question: Où se trouve l’erreur ?")
        packet["evidence"] = ["Les mesures sont contradictoires et la cause reste inconnue."]
        self.assertIn("advice", consult.consult(json.dumps(packet).encode(), self.marker, [], None, self.cli))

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
                                        stdout=subprocess.PIPE, check=True, cwd=self.marker.parent,
                                        env=dict(os.environ, HOME=str(self.marker.parent),
                                                 USERPROFILE=str(self.marker.parent),
                                                 AMP_ROUTINE_PROVIDER="codex", AMP_ROUTINE_MODEL="gpt-6.2-sol", AMP_ROUTINE_EFFORT="medium",
                                                 AMP_STRONG_PROVIDER="codex", AMP_SOURCE_REVISION="fixture"))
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

    def test_disabled_provider_stops_before_validation(self):
        def disabled(args, data=None):
            self.assertEqual(args[0], "config")
            return SimpleNamespace(returncode=0, stdout=json.dumps(dict(
                provider="codex", model=consult.MODEL, effort="medium", provider_enabled=False)))
        report = consult.consult(PACKET, self.marker, [], None, disabled)
        self.assertEqual(report["state"], "unavailable")
        self.assertEqual(report["dispatch_count"], 0)
        self.assertFalse(self.marker.exists())
        self.assertNotIn("advice", report)

    def test_decision_evidence(self):
        report = self.ask()
        self.assertEqual(report["served_model"], consult.MODEL)
        self.assertEqual(report["receipt_id"], "test")
        self.assertEqual(report["dispatch_count"], 1)
        self.assertEqual(report["input_tokens"], 21)
        scratch = self.marker.with_name("SCRATCH.md")
        consult.record_decision(scratch, report, ["shared cause"])
        note = scratch.read_text()
        self.assertIn("CONSULT", note)
        self.assertIn(report["receipt_file"], note)
        self.assertNotIn(report["advice"], note)

    def test_provider_insufficient_is_spent_without_advice_or_retry(self):
        for tier, model, effort in (("routine", "gpt-6.2-sol", "medium"),
                                    ("strong", "gpt-6.3-astra", "medium")):
            with self.subTest(tier=tier):
                self.marker.unlink(missing_ok=True)
                self.calls.clear()
                self.insufficient = True
                self.model, self.effort = model, effort
                report = consult.consult(PACKET, self.marker, [], None, self.cli, tier)
                self.assertEqual(report["state"], "insufficient")
                self.assertEqual(report["dispatch_count"], 1)
                self.assertEqual(report["served_model"], model)
                self.assertEqual((report["input_tokens"], report["output_tokens"],
                                  report["reasoning_tokens"], report["cached_tokens"]), (21, 9, 4, 2))
                self.assertEqual(report["request_metrics"]["request_size_bytes"], 500)
                self.assertEqual(report["receipt"], self.body["receipt"])
                self.assertNotIn("advice", report)
                scratch = self.marker.with_name("SCRATCH.md")
                consult.record_decision(scratch, report, [])
                self.assertIn('"request_metrics"', scratch.read_text())
                self.assertIn('"dispatch_count": 1', scratch.read_text())
                with self.assertRaises(ValueError):
                    consult.consult(PACKET, self.marker, [], None, self.cli, tier)
                self.assertEqual([args[0] for args, _ in self.calls], ["config", "validate", "run"])
                for change in (dict(provider="fake"), dict(served_model="other"),
                               dict(dispatch_count=0), dict(synthetic=True)):
                    receipt = dict(self.body["receipt"], **change)
                    result = dict(self.body, receipt=receipt)
                    self.assertNotEqual(consult.check_receipt(result, receipt, self.marker, 2,
                                                              model, "codex", effort), "insufficient")
                self.assertNotEqual(consult.check_receipt(self.body, self.body["receipt"], self.marker, 0,
                                                          model, "codex", effort), "insufficient")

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
