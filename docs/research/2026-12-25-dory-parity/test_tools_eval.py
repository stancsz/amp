"""Exercise the tool scaffold without inference."""
import unittest
import tools_eval as t
from paired_stats import bound, summarize


class ToolTests(unittest.TestCase):
    def test_paired_bounds(self):
        self.assertAlmostEqual(bound(0, 100, True), 1 - 0.025**0.01)
        self.assertAlmostEqual(bound(100, 100, False), 0.025**0.01)
        scores = {( "heldout", i, arm): True for i in range(100) for arm in t.ARMS}
        result = summarize(scores, [("heldout", i) for i in range(100)])
        self.assertTrue(result["meets_minus_5pp"])
        with self.assertRaises(ValueError):
            summarize({}, [("heldout", 0)])

    def test_read_write_test_finish(self):
        case = t.DEV[0]
        files = t.initial(case)
        result, done = t.action_result(case, files, '{"action":"read","file":"spec.txt"}')
        self.assertEqual(result["content"], case[1])
        self.assertFalse(done)
        result, _ = t.action_result(case, files, '{"action":"test"}')
        self.assertFalse(result["passed"])
        source = "def clamp(x, low, high):\n    return min(max(x, low), high)"
        import json
        t.action_result(case, files, json.dumps({"action": "write", "source": source}))
        result, _ = t.action_result(case, files, '{"action":"test"}')
        self.assertTrue(result["passed"])
        self.assertTrue(t.action_result(case, files, '{"action":"finish"}')[1])

    def test_no_path_escape_or_hidden_prompt(self):
        case = t.HELDOUT[0]
        files = t.initial(case)
        self.assertIn("error", t.action_result(case, files, '{"action":"read","file":"../secret"}')[0])
        self.assertNotIn(str(case[4]), str(t.packet(case, [])))
        self.assertEqual(len({c[0] for c in t.DEV + t.HELDOUT}), len(t.DEV + t.HELDOUT))


if __name__ == "__main__":
    unittest.main()
