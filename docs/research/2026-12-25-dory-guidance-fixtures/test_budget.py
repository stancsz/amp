import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "2026-12-25-dory-syntax-guard"))
from guard import FinishGuard


class BudgetTests(unittest.TestCase):
    def test_each_arm_has_independent_cap(self):
        guards = [FinishGuard(), FinishGuard()]
        for guard in guards:
            self.assertEqual(sum(guard.action() for _ in range(25)), 24)
            self.assertFalse(guard.action())
        self.assertEqual([g.calls for g in guards], [24, 24])


if __name__ == "__main__":
    unittest.main()
