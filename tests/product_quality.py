"""Deterministic PQG observations; no external model or network."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/amp/scripts"))
import product_quality as pqg


def ref(root, name, content, scope="project"):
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
        self.assertEqual(self.observe()["reason"], ["high-cost-checkpoint"])
        self.value["planned"]["estimated_seconds"] = 450
        self.assertIsNone(self.observe())
        self.value["planned"]["operation"] = "integration"
        self.assertEqual(self.observe()["reason"], ["high-cost-checkpoint"])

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
