import unittest

from atomic import propose


class AtomicTests(unittest.TestCase):
    def test_valid_invalid_valid(self):
        source, result = propose("x = 1\n", "1", "2", "a.py")
        self.assertIn("updated", result)
        unchanged, result = propose(source, "2", ")", "a.py")
        self.assertEqual(unchanged, source)
        self.assertEqual(result["error"], "invalid Python syntax")
        corrected, result = propose(unchanged, "2", "3", "a.py")
        self.assertEqual(corrected, "x = 3\n")
        self.assertIn("updated", result)

    def test_multistep_syntax_limit(self):
        source = "x = (1)\n"
        unchanged, result = propose(source, "(", "[", "a.py")
        self.assertEqual(unchanged, source)
        self.assertIn("error", result)
        changed, result = propose(source, "(1)", "[1]", "a.py")
        self.assertEqual(changed, "x = [1]\n")
        self.assertIn("updated", result)


if __name__ == "__main__":
    unittest.main()
