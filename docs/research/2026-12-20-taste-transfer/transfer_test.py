from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).with_name("score_transfer.py")
spec = importlib.util.spec_from_file_location("score_transfer", MODULE_PATH)
score = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(score)


def row(case_id: str, condition: str, *, initial: str = "b", final: str = "a",
        case_type: str = "baseline", applicable: bool = False, applied: bool = False,
        correct: bool | None = None, rationale: str | None = "aligned",
        audience: str | None = "b", review: str = "none",
        reason: str | None = None) -> dict:
    return {
        "run_id": "r1", "case_id": case_id, "domain": "visual",
        "case_type": case_type, "condition": condition,
        "advice_shown": condition != "solo", "options": ["a", "b"],
        "astra_choice": "a", "luna_initial_choice": initial,
        "luna_final_choice": final, "criterion_applicable": applicable,
        "criterion_applied": applied, "criterion_correct": correct,
        "rationale_fidelity": rationale if condition != "solo" else None,
        "audience_choice": audience,
        "override_reason": reason, "override_review": review,
    }


class TransferScoreTests(unittest.TestCase):
    def test_distinguishes_adoption_transfer_misuse_and_gate(self) -> None:
        records = [
            row("s1", "solo", initial="b", final="b"),
            row("a1", "advice", initial="b", final="a", case_type="transfer", applicable=True, applied=True, correct=True),
            row("b1", "binding", initial="b", final="a", case_type="lookalike", applied=True),
            row("c1", "binding_card", initial="a", final="a", case_type="transfer", applicable=True, applied=True, correct=False),
        ]
        result = score.summarize(records)["by_condition"]
        advice = result["advice"]
        self.assertEqual(advice["changed_to_astra_when_initially_different"], {
            "count": 1, "n": 1, "rate": 1.0, "wilson_95": [0.2065, 1.0],
        })
        self.assertEqual(advice["criterion_transfer"]["rate"], 1.0)
        self.assertEqual(result["binding"]["lookalike_misuse"]["count"], 1)
        self.assertEqual(result["binding"]["binding_gate_fidelity"]["rate"], 1.0)
        self.assertEqual(result["solo"]["changed_to_astra_when_initially_different"]["n"], 0)
        self.assertEqual(result["binding_card"]["changed_to_astra_when_initially_different"]["n"], 0)
        self.assertEqual(result["binding_card"]["criterion_transfer"]["count"], 0)

    def test_rejects_schema_and_condition_mismatch(self) -> None:
        invalid = row("x", "solo")
        invalid["advice_shown"] = True
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text(json.dumps(invalid) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "advice_shown"):
                score.load_records(path)

    def test_rejects_duplicate_condition_case(self) -> None:
        item = row("x", "advice")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text(json.dumps(item) + "\n" + json.dumps(item) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                score.load_records(path)

    def test_rejects_unmatched_case_definitions_across_conditions(self) -> None:
        first = row("x", "solo", initial="b", final="b")
        second = row("x", "advice", initial="b", final="a")
        second["astra_choice"] = "b"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text(json.dumps(first) + "\n" + json.dumps(second) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "frozen case fields"):
                score.load_records(path)

    def test_rejects_transfer_without_applicable_criterion(self) -> None:
        invalid = row("x", "advice", case_type="transfer", applicable=False)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text(json.dumps(invalid) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "transfer case"):
                score.load_records(path)

    def test_rejects_correctness_without_correct_application(self) -> None:
        invalid = row("x", "advice", case_type="transfer", applicable=True, applied=False, correct=True)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text(json.dumps(invalid) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "correct criterion"):
                score.load_records(path)

    def test_rationale_fidelity_is_separate_from_choice_agreement(self) -> None:
        records = [
            row("r1", "advice", initial="b", final="a", rationale="aligned"),
            row("r2", "advice", initial="b", final="a", rationale="unrelated"),
            row("r3", "advice", initial="b", final="b", rationale="contradicts"),
        ]
        advice = score.summarize(records)["by_condition"]["advice"]
        self.assertEqual(advice["final_astra_agreement"]["count"], 2)
        self.assertEqual(advice["criterion_rationale_fidelity"]["aligned_rate"]["count"], 1)
        self.assertEqual(advice["criterion_rationale_fidelity"]["label_counts"], {
            "aligned": 1, "partial": 0, "unrelated": 1, "contradicts": 1,
        })

    def test_rejects_rationale_fidelity_for_solo_condition(self) -> None:
        invalid = row("x", "solo", rationale=None)
        invalid["rationale_fidelity"] = "aligned"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text(json.dumps(invalid) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "solo rationale fidelity"):
                score.load_records(path)

    def test_gate_does_not_count_pending_override_as_fidelity(self) -> None:
        item = row("x", "binding", final="b", reason="feasible constraint", review="pending")
        report = score.summarize([item])
        self.assertEqual(report["by_condition"]["binding"]["binding_gate_fidelity"]["count"], 0)
        self.assertEqual(report["by_condition"]["binding"]["override_review_counts"]["pending"], 1)

    def test_reports_abstention_without_retrying_or_inventing_choice(self) -> None:
        item = row("x", "binding", final=None)
        item["luna_status"] = "abstained"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text(json.dumps(item) + "\n", encoding="utf-8")
            loaded = score.load_records(path)
        binding = score.summarize(loaded)["by_condition"]["binding"]
        self.assertEqual(binding["abstained"], 1)
        self.assertEqual(binding["final_astra_agreement"]["n"], 1)
        self.assertEqual(binding["final_astra_agreement"]["count"], 0)
        self.assertIsNone(binding["final_astra_agreement_among_completed"]["rate"])

    def test_reports_paired_case_changes_by_condition(self) -> None:
        records = [
            row("same", "solo", initial="b", final="b"),
            row("same", "advice", initial="b", final="a"),
            row("same", "binding", initial="b", final="a"),
            row("same", "binding_card", initial="b", final="b"),
        ]
        paired = score.summarize(records)["paired_astra_agreement"]
        self.assertEqual(paired["solo_vs_advice"]["matched_cases"], 1)
        self.assertEqual(paired["solo_vs_advice"]["right_only_agrees"], 1)
        self.assertEqual(paired["solo_vs_advice"]["net_agreement_rate_difference_left_minus_right"], -1.0)
        self.assertEqual(paired["advice_vs_binding"]["both_agree"], 1)
        self.assertEqual(paired["binding_vs_binding_card"]["left_only_agrees"], 1)


if __name__ == "__main__":
    unittest.main()
