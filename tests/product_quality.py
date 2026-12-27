"""Deterministic PQG observations; no external model or network."""
import hashlib
import json
from pathlib import Path
import sys
import struct
import zlib
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/amp/scripts"))
import product_quality as pqg


def png(content):
    def chunk(kind, payload):
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind+payload))
    rgb = hashlib.sha256(content).digest()[:3]
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1,1,8,2,0,0,0)) + chunk(b"IDAT",zlib.compress(b"\x00"+rgb)) + chunk(b"IEND", b"")


def ref(root, name, content, scope="project"):
    if name.endswith(".png"):
        content = png(content)
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(content)
    return {"scope": scope, "path": name, "sha256": hashlib.sha256(content).hexdigest()}


class ProductQuality(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        self.folder = Path(tmp.name) / "task"
        self.root.mkdir()
        self.folder.mkdir()
        self.state = {}
        self.manifest = self.folder / pqg.MANIFEST
        self.value = {"version": 1, "criterion": {
            "id": "road-appearance", "target": "Matched bridge and road visually",
            "modality": "visual", "required": True},
            "options": ["correct geometry", "change camera angle"]}
        self.candidate(b"v1")

    def candidate(self, content, change="unknown", compared=None, result="below_target"):
        artifact = ref(self.root, "sample.png", content)
        self.value["artifact"] = artifact
        direct = {"artifact_sha256": artifact["sha256"], "evidence": artifact,
                  "modality": "visual", "result": result, "change": change}
        if compared is not None:
            direct["comparison_sha256"] = compared
        self.value["direct"] = direct
        self.value.pop("technical", None)
        self.value.pop("planned", None)
        return artifact["sha256"]

    def proof(self, **fields):
        return {"artifact_sha256": self.value["artifact"]["sha256"],
                "evidence": ref(self.root, "test.json", b"fixture"), **fields}

    def observe(self):
        self.manifest.write_text(json.dumps(self.value))
        return pqg.observe(self.folder, self.root, self.state)

    def test_first_sample_dedup_and_nonmaterial_routine_change(self):
        self.assertEqual(self.observe()["reason"], ["first-product-sample"])
        self.assertIsNone(self.observe())
        self.value["options"] = ["cosmetic name editing", "still no new observation"]
        self.assertIsNone(self.observe())
        self.candidate(b"v2", result="pass")
        self.assertIsNone(self.observe())

    def test_technical_pass_is_not_visual_evidence(self):
        self.value.pop("direct")
        self.value["technical"] = self.proof(passed=True)
        r = self.observe()
        self.assertEqual(r["reason"], ["technical-pass-without-product-evidence"])
        self.assertFalse(r["ready"])
        self.assertIn("No model dispatch", pqg.reminder(r, can_consider=True))
        self.assertIsNone(self.observe())

    def test_two_matched_stagnant_versions_and_no_duplicate(self):
        first = self.value["artifact"]["sha256"]
        self.observe()
        second = self.candidate(b"v2", "unchanged", first)
        self.assertIsNone(self.observe())
        self.assertIsNone(self.observe())
        third = self.candidate(b"v3", "worse", second)
        self.assertEqual(self.observe()["reason"], ["quality-stagnation"])
        self.assertIsNone(self.observe())
        self.candidate(b"v4", "unchanged", third)
        self.assertIsNone(self.observe())

    def test_unmatched_comparison_and_improvement_reset_stagnation(self):
        first = self.value["artifact"]["sha256"]
        self.observe()
        second = self.candidate(b"v2", "unchanged", first)
        self.observe()
        third = self.candidate(b"v3", "improved", second)
        self.assertIsNone(self.observe())
        fourth = self.candidate(b"v4", "unchanged", third)
        self.assertIsNone(self.observe())
        self.candidate(b"v5", "unchanged", first)
        self.assertIsNone(self.observe())
        self.assertNotEqual(fourth, first)

    def test_explicit_time_boundary_and_coalesced_reasons(self):
        self.value["planned"] = self.proof(operation="scale", estimated_seconds=10, threshold_seconds=300)
        self.assertEqual(self.observe()["reason"], ["first-product-sample"])
        self.value["planned"]["estimated_seconds"] = 300
        self.assertIn("high-cost-checkpoint", self.observe()["reason"])
        self.value["planned"]["estimated_seconds"] = 450
        self.assertIsNone(self.observe())
        self.value["planned"]["operation"] = "integration"
        self.assertIn("high-cost-checkpoint", self.observe()["reason"])

    def test_high_cost_plan_can_request_planning_only_review(self):
        self.value.pop("direct")
        self.value["baseline"] = ref(self.root, "target.png", b"reference")
        self.value["planned"] = self.proof(operation="integration", estimated_seconds=600, threshold_seconds=300)
        r = self.observe()
        self.assertTrue(r["ready"])
        self.assertTrue(r["plan_only"])
        self.assertIn("cannot be certified", pqg.reminder(r, can_consider=True))

    def test_producer_records_valid_manifest_atomically_and_retains_prior_on_invalid(self):
        scratch = self.folder / "SCRATCH.md"
        scratch.write_text("Task")
        manifest = pqg.record(self.value, scratch, self.root)
        original = manifest.read_bytes()
        self.assertFalse(list(self.folder.glob(".pqg-*")))
        self.value["direct"]["artifact_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            pqg.record(self.value, scratch, self.root)
        self.assertEqual(manifest.read_bytes(), original)

    def test_pending_ready_after_options_and_direct_result_arrive(self):
        self.value["options"] = []
        self.value["direct"]["result"] = "unknown"
        first = self.observe()
        self.assertFalse(first["ready"])
        self.assertIsNone(self.observe())
        self.value["options"] = ["one", "other"]
        self.assertIsNone(self.observe())
        self.value["direct"]["result"] = "below_target"
        # Resume from persisted state, same artifact.
        self.state = json.loads(json.dumps(self.state))
        second = self.observe()
        self.assertTrue(second["ready"])
        self.assertEqual(second["candidate"], first["candidate"])
        self.assertIsNone(self.observe())
        self.assertEqual(self.state["pqg_candidates"][second["candidate"]]["phase"], "product-ready")
        self.assertNotIn("disposition", self.state["pqg_candidates"][second["candidate"]])

    def test_technical_only_candidate_reopens_when_real_product_evidence_arrives(self):
        direct = self.value.pop("direct")
        self.value["technical"] = self.proof(passed=True)
        self.assertFalse(self.observe()["ready"])
        self.value["direct"] = direct
        r = self.observe()
        self.assertTrue(r["ready"])
        self.assertIn("technical-pass-without-product-evidence", r["reason"])

    def test_noop_notification_cache_rehashes_changed_bytes(self):
        self.observe()
        with patch.object(pqg, "_reference", wraps=pqg._reference) as ref:
            self.assertIsNone(self.observe())
            self.assertEqual(ref.call_count, 0)
            (self.root/"sample.png").write_bytes(png(b"changed"))
            self.assertEqual(self.observe()["reason"], ["invalid-evidence"])
            self.assertGreater(ref.call_count, 0)

    def test_reject_fake_visual_even_with_matching_hash(self):
        path = self.root/"sample.png"
        path.write_bytes(b"not an image")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.value["artifact"]["sha256"] = digest
        self.value["direct"]["artifact_sha256"] = digest
        self.value["direct"]["evidence"]["sha256"] = digest
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])

    def feedback(self, candidate, disposition="local-resolved"):
        return dict(candidate=candidate["candidate"], artifact_sha256=candidate["artifact"],
                    criterion_definition=candidate["definition"], disposition=disposition,
                    action="Inspect matched view", criterion="No roadway discontinuity",
                    falsifier="Visible discontinuity in control", observation="No approval implied")

    def test_feedback_deferred_then_ready_and_receipt_link(self):
        scratch = self.folder/"SCRATCH.md"
        scratch.write_text("Task")
        self.value["options"] = []
        self.observe()
        candidate = next(iter(self.state["pqg_candidates"]))
        group = self.state["pqg_candidates"][candidate]
        candidate = dict(candidate=candidate, artifact=group["artifact"], definition=group["definition"])
        statefile = self.folder/"auto-amp.json"
        statefile.write_text(json.dumps(self.state))
        pqg.dispose(self.feedback(candidate, "deferred"), scratch, self.root)
        self.state = json.loads(statefile.read_text())
        self.value["options"] = ["option A", "option B"]
        ready = self.observe()
        self.assertEqual(ready["candidate"], candidate["candidate"])
        statefile.write_text(json.dumps(self.state))
        wrong = dict(self.feedback(ready, "reviewed"), receipt_id="fixture", slot=1)
        with self.assertRaises((ValueError, OSError)):
            pqg.dispose(wrong, scratch, self.root)
        packet = b'{"schema_version":1,"operation":"ask","payload":{},"goal":"Review exact fixture"}'
        pqg.prepare_consultation(ready["candidate"], scratch, self.root, 1, packet)
        (self.folder/"consultation.01.once").write_text("fixture")
        (self.folder/"consultation.01-test.jsonl").write_text(json.dumps(dict(
            receipt_id="fixture", operation="ask", outcome="completed", synthetic=False,
            dispatch_count=1, provider="codex", served_model="astra", profile={"model":"astra"})))
        pqg.bind_consultation(ready["candidate"], scratch, 1, {"state":"advice-pending-verification"})
        feedback = pqg.dispose(wrong, scratch, self.root)
        self.assertEqual(feedback["receipt_id"], "fixture")
        self.assertEqual(feedback["acceptance"], "unverified")
        self.assertEqual(json.loads(statefile.read_text())["pqg_candidates"][ready["candidate"]]["phase"], "disposed")

    def test_stale_feedback_cannot_use_metadata_cache(self):
        scratch = self.folder/"SCRATCH.md"
        scratch.write_text("Task")
        ready = self.observe()
        statefile = self.folder/"auto-amp.json"
        statefile.write_text(json.dumps(self.state))
        (self.root/"sample.png").write_bytes(png(b"changed"))
        with self.assertRaises(ValueError):
            pqg.dispose(self.feedback(ready), scratch, self.root)

    def test_queue_keeps_two_distinct_criteria_before_hook(self):
        scratch = self.folder/"SCRATCH.md"
        scratch.write_text("Task")
        pqg.record(self.value, scratch, self.root)
        self.value["criterion"]["id"] = "other-visual"
        pqg.record(self.value, scratch, self.root)
        self.assertEqual(len(pqg.observe_all(self.folder,self.root,self.state)),2)
        self.assertEqual(pqg.observe_all(self.folder,self.root,self.state),[])

    def test_unknown_cost_is_not_zero(self):
        self.value["planned"] = self.proof(operation="scale", estimated_seconds=None, threshold_seconds=300)
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])
        self.assertIsNone(self.observe())

    def test_wrong_version_or_modality_does_not_count(self):
        self.value["direct"]["artifact_sha256"] = "1" * 64
        self.assertFalse(self.observe()["ready"])
        self.assertIsNone(self.observe())
        self.value["direct"]["artifact_sha256"] = self.value["artifact"]["sha256"]
        self.value["direct"]["modality"] = "performance"
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])
        self.value["direct"]["modality"] = "visual"
        self.assertEqual(self.observe()["reason"], ["first-product-sample"])

    def test_wrong_bytes_and_out_of_scope_rejected(self):
        (self.root / "sample.png").write_bytes(b"changed")
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])
        self.value["artifact"]["path"] = "../task/product-quality.json"
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])

    def test_no_manifest_or_settled_choice(self):
        self.assertIsNone(pqg.observe(self.folder, self.root, self.state))
        self.value["options"] = []
        r = self.observe()
        self.assertFalse(r["ready"])
        self.assertNotIn("select the existing authorized strong-tier", pqg.reminder(r, can_consider=True))

    def test_optional_criterion_no_new_blocker(self):
        self.value["criterion"]["required"] = False
        self.value.pop("direct")
        self.value["technical"] = self.proof(passed=True)
        r = self.observe()
        self.assertFalse(r["required"])
        self.assertIn("Continue independent work", pqg.reminder(r))
        self.assertIn("no new blocker", pqg.reminder(r))

    def test_task_evidence_path_and_bound(self):
        r = ref(self.folder, "pqg-evidence/bridge.png", b"within", "task")
        self.value["artifact"] = r
        self.value["direct"]["artifact_sha256"] = r["sha256"]
        self.value["direct"]["evidence"] = r
        self.assertEqual(self.observe()["reason"], ["first-product-sample"])

    def test_reminder_respects_available_slot_and_never_dispatches(self):
        r = self.observe()
        self.assertTrue(r["ready"])
        self.assertIn("No automatic dispatch", pqg.reminder(r, can_consider=False))
        line = pqg.reminder(r, can_consider=True, stall="weak")
        self.assertIn("do not consult twice", line)
        self.assertIn("same consultation ledger/slot", line)
        self.assertIn("text-only reviewers", line)


if __name__ == "__main__":
    unittest.main()
