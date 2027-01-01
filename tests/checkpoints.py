import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "amp" / "scripts"))
import checkpoints as cp


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.scratch = self.root / "SCRATCH.md"
        self.scratch.write_text("# Task\n", encoding="utf-8")
        self.source = self.root / "observation.txt"
        self.source.write_text("observed original failure", encoding="utf-8")
        cp.initialize(self.scratch, "test-task")

    def ref(self, path):
        return {"path": str(path), "sha256": cp.digest(path)}

    def event(self, **kwargs):
        e = dict(id="r1", kind="recovery", problem="build identity", choice="inspect target",
                 question="Which target failed?", material=kwargs.get("kind", "recovery") != "recovery", failures=0, minutes=0,
                 related=True, negligible=False, sol_failed=False, consequential=False,
                 evidence={str(self.source): cp.digest(self.source)})
        e.update(kwargs)
        if e["failures"] and "attempt" not in e:
            e["attempt"] = e["id"]
        return e

    def test_mandatory_taste_and_user_choice(self):
        e = self.event(kind="taste", delegated=True, local_check="compare", local_result="blue")
        self.assertEqual(cp.evaluate(e)["status"], "CONSULT_REQUIRED")
        e.update(user_choice=e["choice"])
        self.assertEqual(cp.evaluate(e)["status"], "LOCAL_RESOLVED")
        e.update(explicit=True)
        self.assertEqual(cp.evaluate(e)["status"], "CONSULT_REQUIRED")
        with self.assertRaises(ValueError):
            cp.evaluate(self.event(kind="taste", delegated=True, user_choice="red"))

    def test_thresholds_and_deciding_check(self):
        for fields, tier in [
            ({"failures": 2}, "routine"),
            ({"minutes": 15}, "routine"),
            ({"related": True}, "routine"),
            ({"negligible": True}, "routine"),
            ({"failures": 3, "consequential": True}, "strong"),
            ({"minutes": 20, "consequential": True}, "strong"),
            ({"sol_failed": True, "consequential": True}, "strong"),
            ({"failures": 3}, "routine"),
        ]:
            with self.subTest(fields=fields):
                self.assertEqual(cp.evaluate(self.event(**({"related": False} | fields)))["tier"], tier)
        self.assertEqual(cp.evaluate(self.event(related=False, reason="No recovery trigger"))["status"],
                         "NOT_APPLICABLE")
        e = self.event(local_check="compare binary", local_result="wrong binary")
        self.assertEqual(cp.evaluate(e)["status"], "LOCAL_RESOLVED")
        e["evidence"] = {}
        with self.assertRaises(ValueError):
            cp.evaluate(e)

    def test_history_continuity_and_downgrade(self):
        e = self.event(failures=2, consequential=True, material=True)
        cp.record(self.scratch, "test-task", e)
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", dict(e, failures=1))
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", dict(e, material=False))
        next_event = self.event(id="r2", failures=1, consequential=True)
        self.assertEqual(cp.evaluate_task(self.scratch, "test-task", next_event)["tier"], "strong")
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", e, {"status": "LOCAL_RESOLVED"})
        self.assertEqual(cp.summary(self.scratch, "test-task")["events"], 1)

    def test_recovery_attempts_accumulate_without_double_counting(self):
        first = self.event(failures=2, consequential=True)
        cp.record(self.scratch, "test-task", first)
        cp.record(self.scratch, "test-task", first)
        second = self.event(id="r2", failures=1, consequential=True)
        self.assertEqual(cp.evaluate_task(self.scratch, "test-task", second)["tier"], "strong")
        cp.record(self.scratch, "test-task", second)
        self.assertEqual(cp.summary(self.scratch, "test-task")["events"], 2)
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", dict(second, attempt="other"))

    def test_closed_earlier_decision_does_not_retroactively_change_tier(self):
        first = self.event(failures=2)
        first["receipt"] = self.receipt(first)
        cp.record(self.scratch, "test-task", first)
        second = self.event(id="r2", failures=1, consequential=False,
                            local_check="inspect target", local_result="target identified")
        cp.record(self.scratch, "test-task", second)
        self.assertTrue(cp.audit(self.scratch, "test-task")["ok"])

    def test_stale_evidence_reopen_and_partial_audit(self):
        e = self.event(local_check="inspect", local_result="correct target")
        cp.record(self.scratch, "test-task", e)
        a = cp.audit(self.scratch, "test-task")
        self.assertTrue(a["ok"])
        self.assertEqual(len(a["missing"]), 4)
        self.source.write_text("new evidence", encoding="utf-8")
        self.assertFalse(cp.audit(self.scratch, "test-task")["ok"])
        e["evidence"][str(self.source)] = cp.digest(self.source)
        e["local_result"] = "new target differs"
        cp.record(self.scratch, "test-task", e)
        self.assertTrue(cp.audit(self.scratch, "test-task")["ok"])
        self.assertEqual(cp.summary(self.scratch, "test-task")["events"], 2)

    def receipt(self, e, model="gpt-6.2-sol", rid="receipt-1"):
        # Offline fixtures exercise structural validation, not provider authentication.
        response = self.root / "attempt.response.json"
        response.write_text(json.dumps({
            "schema_version": 1, "status": "completed", "operation": "ask",
            "receipt_id": rid, "receipt_write_failed": False,
            "contribution": {"type": "insight", "text": "Inspect the target identity."},
            "receipt": {"receipt_id": rid, "outcome": "completed", "operation": "ask", "provider": "codex",
                        "synthetic": False, "dispatch_count": 1, "served_model": model,
                        "profile": {"model": model}}}), encoding="utf-8")
        log = self.root / "attempt.jsonl"
        log.write_text(json.dumps(json.loads(response.read_text(encoding="utf-8"))["receipt"]) + "\n",
                       encoding="utf-8")
        marker = self.root / "consultation.01.once"
        marker.write_text(rid + "\n", encoding="utf-8")
        request = response.with_suffix(".request.json")
        request.write_text(json.dumps({"goal": e["problem"], "evidence": []}), encoding="utf-8")
        binding = response.with_suffix(".binding.json")
        binding.write_text(json.dumps({"task_id": "test-task", "provider": "codex", "model": model,
                                       "event_sha256": cp.event_hash(e),
                                       "response_sha256": cp.digest(response),
                                       "request_sha256": cp.digest(request), "marker": marker.name,
                                       "receipt_id": rid, "tier": "routine" if model.endswith("sol") else "strong"}),
                           encoding="utf-8")
        proof = self.root / "advice.json"
        proof.write_text(json.dumps({"task_id": "test-task", "checkpoint_id": e["id"],
                                     "problem": e["problem"], "receipt_id": rid,
                                     "event_sha256": cp.event_hash(e),
                                     "response_sha256": cp.digest(response), "verified": True,
                                     "observation": "Target identity confirmed"}), encoding="utf-8")
        return dict(response=self.ref(response), marker=self.ref(marker), advice=self.ref(proof),
                    verified=True, observation="Target identity confirmed")

    def test_receipt_binding_and_no_replay(self):
        e = self.event()
        e["receipt"] = self.receipt(e)
        self.assertEqual(cp.record(self.scratch, "test-task", e)["status"], "CONSULTED")
        self.assertTrue(cp.audit(self.scratch, "test-task")["ok"])
        without_receipt = {k: v for k, v in e.items() if k != "receipt"}
        self.assertEqual(cp.evaluate_task(self.scratch, "test-task",
                                          dict(without_receipt, id="r2"))["status"], "BLOCKED")
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", dict(e, id="r2"))
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", dict(e, question="Different question?"))
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "different-task", e)
        marker = Path(e["receipt"]["marker"]["path"])
        marker.write_text("other receipt", encoding="utf-8")
        self.assertFalse(cp.audit(self.scratch, "test-task")["ok"])

    def test_wrong_model_synthetic_and_unverified(self):
        e = self.event(kind="commitment")
        e["receipt"] = self.receipt(e)
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", e)
        del e["receipt"]
        e["receipt"] = self.receipt(e, model="gpt-6.3-astra")
        e["receipt"]["verified"] = False
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", e)
        e["receipt"]["verified"] = True
        response = Path(e["receipt"]["response"]["path"])
        body = json.loads(response.read_text(encoding="utf-8"))
        body["receipt"]["synthetic"] = True
        response.write_text(json.dumps(body), encoding="utf-8")
        e["receipt"]["response"] = self.ref(response)
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", e)

    def test_insufficient_dispatch_is_spent_but_never_advice(self):
        e = self.event()
        cp.record(self.scratch, "test-task", e)
        refs = self.receipt(e)
        response = Path(refs["response"]["path"])
        body = json.loads(response.read_text(encoding="utf-8"))
        body.update(status="insufficient")
        body.pop("contribution")
        body["receipt"]["outcome"] = "insufficient"
        response.write_text(json.dumps(body), encoding="utf-8")
        log = self.root / "attempt.jsonl"
        log.write_text(json.dumps(body["receipt"]) + "\n", encoding="utf-8")
        binding = response.with_suffix(".binding.json")
        data = json.loads(binding.read_text(encoding="utf-8"))
        data["response_sha256"] = cp.digest(response)
        binding.write_text(json.dumps(data), encoding="utf-8")
        refs["response"] = self.ref(response)
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", dict(e, receipt=refs))
        resolved = dict(e, local_check="inspect target", local_result="identity confirmed")
        cp.record(self.scratch, "test-task", resolved)
        self.assertTrue(cp.audit(self.scratch, "test-task")["ok"])
        log.write_text("{}", encoding="utf-8")
        self.assertFalse(cp.audit(self.scratch, "test-task")["ok"])

    def test_native_provider_models_and_binding(self):
        for tier, model in (("routine", "gpt-6-luna"), ("routine", "gpt-6.2-sol"),
                            ("strong", "gpt-6.3-astra")):
            binding = dict(provider="openai-api", model=model)
            receipt = dict(provider="openai-api", served_model=model + "-2026-12-28",
                           profile=dict(model=model))
            self.assertTrue(cp.model_matches(binding, receipt, tier))
            self.assertFalse(cp.model_matches(dict(binding, provider="codex"), receipt, tier))
            self.assertFalse(cp.model_matches(binding, dict(receipt, served_model="wrong"), tier))
            self.assertFalse(cp.model_matches(binding, dict(receipt, profile=dict(model="wrong")), tier))
            self.assertFalse(cp.model_matches(dict(binding, model="wrong"), receipt, tier))
            other = "gpt-6-luna" if model == "gpt-6.2-sol" else "gpt-6.2-sol"
            self.assertFalse(cp.model_matches(binding, dict(receipt, served_model=other), tier))
            self.assertFalse(cp.model_matches(binding, dict(receipt, profile=dict(model=other)), tier))
            self.assertFalse(cp.model_matches(binding, dict(receipt, served_model=other + "-2026-12-28"), tier))

    def test_success_requires_persisted_matching_log(self):
        e = self.event()
        e["receipt"] = self.receipt(e)
        (self.root / "attempt.jsonl").write_text("{}", encoding="utf-8")
        with self.assertRaises(ValueError):
            cp.record(self.scratch, "test-task", e)

    def test_unmatched_marker_and_missing_history(self):
        (self.root / "consultation.02.once").write_text("unknown", encoding="utf-8")
        self.assertFalse(cp.audit(self.scratch, "test-task")["ok"])
        self.assertTrue(cp.participates(self.scratch))
        with self.assertRaises(ValueError):
            cp.initialize(self.scratch, "other-task")

    def test_all_kinds_and_cli(self):
        for kind in cp.KINDS:
            e = self.event(id=kind, kind=kind, delegated=False, material=False, related=False,
                           reason="No delegated choice or uncertainty")
            cp.record(self.scratch, "test-task", e)
        self.assertTrue(cp.audit(self.scratch, "test-task")["ok"])
        self.assertEqual(cp.audit(self.scratch, "test-task")["missing"], [])
        result = subprocess.run([sys.executable, cp.__file__, "audit", "--scratch", str(self.scratch),
                                 "--task", "test-task"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["ok"])

    def test_missing_observations_fail_closed(self):
        for field in ("material", "failures", "minutes", "related", "negligible", "sol_failed", "consequential"):
            e = self.event()
            del e[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                cp.record(self.scratch, "test-task", e)


if __name__ == "__main__":
    unittest.main()
