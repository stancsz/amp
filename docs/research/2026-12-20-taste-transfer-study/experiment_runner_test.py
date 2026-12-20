import importlib.util
import itertools
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("experiment_runner.py")
SPEC = importlib.util.spec_from_file_location("taste_experiment_runner", SCRIPT)
runner = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(runner)


class ExperimentRunnerTests(unittest.TestCase):
    def setUp(self):
        self.case = {
            "case_id": "case-1",
            "domain": "visual_hierarchy",
            "audience": "new players",
            "goal": "Find the action quickly.",
            "hard_constraints": ["Keep labels readable."],
            "options": [{"id": "A", "description": "Use a compact label."},
                        {"id": "B", "description": "Use a decorative label."}],
            "output_form": "Choose one option.",
        }

    def test_schedule_is_seeded_and_balances_three_conditions(self):
        ids = [f"case-{i}" for i in range(12)]
        schedule = runner.schedule(ids, seed=19)
        self.assertEqual(schedule, runner.schedule(ids, seed=19))
        self.assertEqual(len(schedule), 36)
        for case_id in ids:
            self.assertCountEqual([r["condition"] for r in schedule if r["case_id"] == case_id], runner.CONDITIONS)
        orders = {}
        for case_id in ids:
            order = tuple(r["condition"] for r in schedule if r["case_id"] == case_id)
            orders[order] = orders.get(order, 0) + 1
        self.assertEqual(set(orders), set(itertools.permutations(runner.CONDITIONS)))
        self.assertEqual(set(orders.values()), {2})

    def test_card_arm_hides_case_specific_astra_answer(self):
        packet = runner.request_for(
            self.case, role="followup", condition="binding_card",
            astra={"type": "selection", "option_id": "A", "why": "Keep labels scannable."},
            initial={"type": "selection", "option_id": "B", "why": "Looks more expressive."},
            card="Keep labels scannable for new players.",
        )
        serialized = str(packet)
        self.assertIn("principle card", serialized)
        self.assertNotIn("independent recommendation", serialized)
        self.assertNotIn(json.dumps({"type": "selection", "option_id": "A", "why": "Keep labels scannable."}), serialized)
        self.assertNotIn("case_type", serialized)

    def test_advice_and_binding_show_astra_answer(self):
        astra = {"type": "selection", "option_id": "A", "why": "Keep labels scannable."}
        initial = {"type": "selection", "option_id": "B", "why": "Looks more expressive."}
        for condition in ("advice", "binding"):
            packet = runner.request_for(self.case, role="followup", condition=condition, astra=astra, initial=initial)
            self.assertTrue(any("independent recommendation" in line for line in packet["evidence"]))
            self.assertIn("option_id", str(packet["evidence"]))

    def test_rejected_response_cannot_be_replaced_under_same_run(self):
        with tempfile.TemporaryDirectory() as folder:
            run_dir = Path(folder)
            response = run_dir / "responses/call.json"
            response.parent.mkdir()
            response.write_text('{"status":"rejected"}', encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "start a new run"):
                runner.invoke(Path("amp"), {}, model="gpt-6-luna", provider="codex", run_dir=run_dir, call_id="call")

    def test_cached_response_requires_exact_saved_request(self):
        with tempfile.TemporaryDirectory() as folder:
            run_dir = Path(folder)
            for name in ("requests", "responses", "markers"):
                (run_dir / name).mkdir()
            packet = {"goal": "Choose A"}
            (run_dir / "requests/call.json").write_text(json.dumps(packet, indent=2) + "\n", encoding="utf-8")
            (run_dir / "markers/call.once").write_text("used\n", encoding="utf-8")
            (run_dir / "responses/call.json").write_text(json.dumps({
                "status": "completed", "contribution": {"option_id": "A"},
                "receipt": {"dispatch_count": 1, "served_model": "gpt-6-luna"},
            }), encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "saved request differs"):
                runner.invoke(Path("amp"), {"goal": "Choose B"}, model="gpt-6-luna", provider="codex", run_dir=run_dir, call_id="call")

    def test_cached_live_response_rejects_synthetic_or_wrong_model(self):
        with self.assertRaisesRegex(RuntimeError, "synthetic response"):
            runner._check_response({"status": "completed", "contribution": {}, "receipt": {
                "dispatch_count": 1, "served_model": "gpt-6-luna", "outcome": "completed", "synthetic": True}},
                call_id="call", model="gpt-6-luna", provider="codex")
        with self.assertRaisesRegex(RuntimeError, "served model mismatch"):
            runner._check_response({"status": "completed", "contribution": {}, "receipt": {
                "dispatch_count": 1, "served_model": "gpt-6.3-astra", "outcome": "completed"}},
                call_id="call", model="gpt-6-luna", provider="codex")

    def test_one_dispatch_abstention_is_a_terminal_outcome(self):
        runner._check_response({"status": "abstained", "receipt": {
            "dispatch_count": 1, "served_model": "gpt-6-luna", "outcome": "abstained"}},
            call_id="call", model="gpt-6-luna", provider="codex")
        runner._check_response({"status": "insufficient", "receipt": {
            "dispatch_count": 1, "served_model": "gpt-6-luna", "outcome": "insufficient"}},
            call_id="call", model="gpt-6-luna", provider="codex")

    def test_receipt_write_failure_stops_reconciliation(self):
        with self.assertRaisesRegex(RuntimeError, "no retry"):
            runner._check_response({"status": "completed", "contribution": {}, "receipt_write_failed": True,
                "receipt": {"dispatch_count": 1, "served_model": "gpt-6-luna", "outcome": "completed"}},
                call_id="call", model="gpt-6-luna", provider="codex")

    def test_persisted_receipt_must_match_response(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "receipt.jsonl"
            receipt = {"receipt_id": "r1", "dispatch_count": 1, "outcome": "completed"}
            response = {"receipt": receipt}
            path.write_text(json.dumps(receipt) + "\n", encoding="utf-8")
            runner._check_receipt_artifact(path, response, call_id="call")
            path.write_text(json.dumps({**receipt, "receipt_id": "r2"}) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "response/receipt artifact mismatch"):
                runner._check_receipt_artifact(path, response, call_id="call")


if __name__ == "__main__":
    unittest.main()
