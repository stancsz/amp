from __future__ import annotations

import json
import sys
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import build_case_bank

PROMPT_FIELDS = {"case_id", "domain", "audience", "goal", "hard_constraints", "options", "output_form"}


def read_rows(name: str) -> list[dict]:
    return [json.loads(line) for line in (ROOT / name).read_text(encoding="utf-8").splitlines() if line.strip()]


class CaseBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.prompts = read_rows("prompts.jsonl")
        cls.keys = read_rows("design-key.jsonl")

    def test_draft_has_48_cases_balanced_by_domain_and_split(self) -> None:
        self.assertEqual(len(self.prompts), 48)
        self.assertEqual(len(self.keys), 48)
        self.assertEqual(Counter(row["domain"] for row in self.prompts), {
            "visual": 12, "gameplay_onboarding": 12, "copy_voice": 12, "audio_pacing": 12,
        })
        prompt_by_id = {row["case_id"]: row for row in self.prompts}
        self.assertEqual(len(prompt_by_id), 48)
        self.assertEqual(set(prompt_by_id), {row["case_id"] for row in self.keys})
        split_counts = Counter(row["split"] for row in self.keys)
        self.assertEqual(split_counts, {"development": 12, "heldout": 36})
        for domain in {row["domain"] for row in self.prompts}:
            ids = {row["case_id"] for row in self.prompts if row["domain"] == domain}
            domain_keys = [row for row in self.keys if row["case_id"] in ids]
            self.assertEqual(Counter(row["split"] for row in domain_keys), {"development": 3, "heldout": 9})

    def test_clusters_have_three_roles_and_consistent_candidate_criterion(self) -> None:
        grouped = defaultdict(list)
        for row in self.keys:
            grouped[row["cluster_id"]].append(row)
        self.assertEqual(len(grouped), 16)
        for cluster_id, rows in grouped.items():
            with self.subTest(cluster=cluster_id):
                self.assertEqual({row["role"] for row in rows}, {"baseline", "transfer", "lookalike"})
                self.assertEqual(len({row["split"] for row in rows}), 1)
                self.assertEqual(len({row["candidate_criterion"] for row in rows}), 1)

    def test_prompt_file_hides_split_cluster_role_and_candidate_criterion(self) -> None:
        for prompt in self.prompts:
            self.assertEqual(set(prompt), PROMPT_FIELDS)
            self.assertTrue(prompt["audience"] and prompt["goal"] and prompt["hard_constraints"])
            self.assertTrue(all(isinstance(text, str) and text.strip() for text in prompt["hard_constraints"]))
            self.assertGreaterEqual(len(prompt["options"]), 2)
            self.assertEqual(len({option["id"] for option in prompt["options"]}), len(prompt["options"]))
            self.assertTrue(all(isinstance(option.get("description"), str) and option["description"].strip()
                                for option in prompt["options"]))
            self.assertEqual(len({option["description"] for option in prompt["options"]}), len(prompt["options"]))
            self.assertFalse({"split", "cluster_id", "role", "candidate_criterion"} & set(prompt))
        self.assertEqual(len({row["goal"] for row in self.prompts}), 48)

    def test_checked_in_jsonl_matches_deterministic_builder(self) -> None:
        expected_prompts, expected_keys = build_case_bank.build()
        self.assertEqual(self.prompts, expected_prompts)
        self.assertEqual(self.keys, expected_keys)


if __name__ == "__main__":
    unittest.main()
