"""Offline replay checks for the verification policy and timing accounting."""
import importlib.util
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "skills/amp/scripts/verification_loop.py"
SPEC = importlib.util.spec_from_file_location("verification_loop", PATH)
loop = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(loop)


class VerificationLoop(unittest.TestCase):
    def test_repeated_failure_and_blocked_prerequisite(self):
        self.assertEqual(loop.choose({"same_cause_failures": 2}), "diagnose")
        self.assertEqual(loop.choose({"expensive_no_evidence": 2}), "diagnose")
        self.assertEqual(loop.choose({"prerequisite_blocked": True, "full_required": True}), "blocked")
        self.assertEqual(loop.choose({"same_cause_failures": 1}), "local")

    def test_boundaries_and_required_final(self):
        self.assertEqual(loop.choose({"full_needed_for_claim": True}), "local")
        self.assertEqual(loop.choose({"local_evidence_current": True, "evidence_fresh": True}), "accept")
        self.assertEqual(loop.choose({"local_evidence_current": True, "evidence_fresh": True, "boundary_changed": True}), "integration")
        self.assertEqual(loop.choose({"local_evidence_current": True, "evidence_fresh": True, "full_required": True}), "full")
        self.assertEqual(loop.choose({"local_evidence_current": True, "evidence_fresh": True, "full_required": True,
                                      "full_evidence_current": True}), "accept")
        self.assertEqual(loop.choose({"accepted": True, "local_evidence_current": True, "evidence_fresh": True,
                                      "full_required": True}), "full")
        self.assertEqual(loop.choose({"accepted": True, "prerequisite_blocked": True}), "blocked")
        for flag in ("time_at_risk", "budget_exhausted"):
            self.assertEqual(loop.choose({flag: True, "full_required": True}), "replan")
        self.assertEqual(loop.choose({"full_required": True, "local_evidence_current": True, "evidence_fresh": True}), "full")

    def test_stale_cache(self):
        identity = dict(source="a", config="b", dependencies="c")
        self.assertTrue(loop.current_evidence(identity, identity))
        for key in identity:
            self.assertFalse(loop.current_evidence(identity, dict(identity, **{key: "changed"})))
        self.assertFalse(loop.current_evidence({}, {}))
        self.assertEqual(loop.choose({"accepted": True, "local_evidence_current": True,
                                      "full_evidence_current": True, "full_required": True}), "local")
        with self.assertRaises(ValueError):
            loop.choose({"cache_identity": "bad"})
        self.assertEqual(loop.choose({"local_evidence_current": True, "cache_identity": identity,
                                      "current_identity": dict(identity, source="changed")}), "local")
        self.assertEqual(loop.choose({"local_evidence_current": True, "cache_identity": identity,
                                      "current_identity": identity}), "accept")

    def test_overlapping_waits_and_rework(self):
        result = loop.summarize([
            {"start": 0, "end": 10, "kind": "worker_wait"},
            {"start": 2, "end": 8, "kind": "worker_wait"},
            {"start": 9, "end": 12, "kind": "retry"},
            {"start": 14, "end": 16, "kind": "full"},
        ])
        self.assertEqual(result["wall_seconds"], 16)
        self.assertEqual(result["active_union_seconds"], 14)
        self.assertEqual(result["by_kind"]["worker_wait"]["seconds"], 16)
        with self.assertRaises(ValueError):
            loop.summarize([{"start": 2, "end": 1, "kind": "retry"}])

    def test_paired_report_includes_failures_and_unknown_costs(self):
        success = {"seconds": 10, "accepted": True, "full_count": 1}
        failure = {"seconds": 20, "accepted": False, "claimed_success": True, "full_count": 3}
        report = loop.paired_report([{"baseline": failure, "revised": success},
                                     {"baseline": success, "revised": success}])
        self.assertEqual(report["baseline"]["accepted"], 1)
        self.assertEqual(report["baseline"]["tasks"], 2)
        self.assertEqual(report["baseline"]["false_successes"], 1)
        self.assertEqual(report["baseline"]["full_count"], 4)
        self.assertIsNone(report["revised"]["cost"])
        self.assertEqual(report["revised"]["p95_accepted_seconds"], 10)

    def test_invalid_and_missing_observations(self):
        for value in ("false", 0, 1, None):
            with self.assertRaises(ValueError):
                loop.paired_report([{"baseline": {"seconds": 1, "accepted": value},
                                     "revised": {"seconds": 1, "accepted": True}}])
        for value in (-1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                loop.summarize([{"start": 0, "end": value, "kind": "retry"}])
            with self.assertRaises(ValueError):
                loop.paired_report([{"baseline": {"seconds": 1, "accepted": True, "cost": value},
                                     "revised": {"seconds": 1, "accepted": True}}])
        self.assertIsNone(loop.summarize([])["wall_seconds"])
        self.assertIsNone(loop.paired_report([])["baseline"]["full_count"])
        with self.assertRaises(ValueError):
            loop.choose({"accepted": "true"})


if __name__ == "__main__":
    unittest.main()
