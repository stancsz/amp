"""Synthetic accounting controls, no inference."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from adaptive_cost import summarize


class Accounting(unittest.TestCase):
    call = dict(role="lead", model="fixture", input_tokens=10, cached_tokens=3,
                output_tokens=2, loaded_files=["entry"], hooks=[], billed_usd="0.10")
    trial = dict(case="one", task_class="edit", repeat=1, variant="A",
                 verified=True, elapsed_ms=10, handoffs=0, retries=0, calls=[call])

    def test_failures_and_review_count(self):
        failed = dict(self.trial, repeat=2, verified=False, retries=1,
                      calls=[self.call, dict(self.call, role="QA")])
        result = summarize([self.trial, failed])
        self.assertEqual(result["missing_runs_for_observed_cases"], 7)
        row = result["groups"][0]
        self.assertEqual(row["usd_per_verified_success"], "0.30")
        self.assertEqual(row["elapsed_ms"], 20)
        self.assertEqual(row["file_reads"]["entry"], 3)
        self.assertEqual(row["tokens_by_model"]["fixture"]["cached_tokens"], 9)
        self.assertEqual(row["calls_by_role"]["QA"], 1)

    def test_unknown_price_and_no_success(self):
        for trial in [dict(self.trial, verified=False),
                      dict(self.trial, calls=[dict(self.call, billed_usd=None)])]:
            self.assertIsNone(summarize([trial])["groups"][0]["usd_per_verified_success"])

    def test_reject_invalid(self):
        for rows in [[], [self.trial] * 2, [dict(self.trial, verified="false")],
                     [dict(self.trial, calls=[dict(self.call, cached_tokens=11)])]]:
            with self.assertRaises(ValueError):
                summarize(rows)

    def test_matched(self):
        result = summarize(dict(self.trial, case=str(case), repeat=r, variant=v)
                           for case in range(30) for r in (1, 2, 3) for v in "ABC")
        self.assertEqual(result["missing_runs_for_observed_cases"], 0)
        self.assertEqual(result["non_control_cases"], 30)
        self.assertEqual([g["runs"] for g in result["groups"]], [90] * 3)


if __name__ == "__main__":
    unittest.main()
