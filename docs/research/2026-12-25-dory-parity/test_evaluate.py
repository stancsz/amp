"""Offline checks for the synthetic benchmark and its restricted judge."""
import unittest
import evaluate as e


class EvaluationTests(unittest.TestCase):
    def test_correct_and_incorrect(self):
        tests = [((4, 0, 3), 3), ((-1, 0, 3), 0)]
        self.assertTrue(e.check("clamp", "def clamp(x, low, high):\n    return min(max(x, low), high)", tests)["passed"])
        self.assertFalse(e.check("clamp", "def clamp(x, low, high):\n    return x", tests)["passed"])

    def test_rejects_import_and_private_attributes(self):
        for source in ("import os\ndef f():\n    return 1", "def f():\n    return (1).__class__"):
            self.assertFalse(e.check("f", source, [((), 1)])["passed"])

    def test_no_hidden_examples_in_packet(self):
        case = ("f", "f(x) returns x", [((1,), 1)], [(("hidden-sentinel",), "hidden-sentinel")])
        self.assertNotIn("hidden-sentinel", str(e.packet(case)))
        self.assertIn("hidden-sentinel", str(e.packet(case[:2] + (case[3], case[2]))))

    def test_all_cases_have_distinct_names_and_checks(self):
        cases = e.DEV + e.HELDOUT
        self.assertEqual(len(cases), len({c[0] for c in cases}))
        for _, _, visible, hidden in cases:
            self.assertTrue(visible and hidden)


if __name__ == "__main__":
    unittest.main()
