"""Offline checks for local CI mode selection and failure handling."""
import subprocess
import unittest
from unittest.mock import patch

import local_ci


class ModeTests(unittest.TestCase):
    def test_fast_order_and_full_coverage(self):
        fast = local_ci.commands_for(fast=True)
        full = local_ci.commands_for()
        self.assertEqual(fast, ["python -B tests/skill_guides.py", "python -B tests/cost_setup.py", "python -B tests/ci_modes.py"])
        self.assertLess(full.index("cargo fmt --check"), full.index("python -B tests/skill_guides.py"))
        self.assertIn("cargo test --locked --offline", full)
        self.assertEqual(full[-2:], ["python -B tests/ci_modes.py", "python -B tests/archive.py"])
        self.assertEqual(local_ci.commands_for(schemas=True), ["python tests/contracts.py --schemas"])
        with self.assertRaises(ValueError):
            local_ci.commands_for(fast=True, schemas=True)

    def test_stop_on_first_failure(self):
        results = [subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 17)]
        with patch.object(local_ci.subprocess, "run", side_effect=results) as run:
            with self.assertRaises(SystemExit) as failure:
                for command in local_ci.commands_for(fast=True) + ["never-run"]:
                    local_ci.run(*command.split())
        self.assertEqual(failure.exception.code, 17)
        self.assertEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()

