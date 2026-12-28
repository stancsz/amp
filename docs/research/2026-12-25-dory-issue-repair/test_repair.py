import json
from pathlib import Path
import tempfile
import unittest

import container_tool as tools
import repair


class RepairTests(unittest.TestCase):
    def test_prompt_excludes_nonpublic_fields(self):
        packet = repair.prompt({"problem_statement": "Fix the error", "patch": "SECRET", "test_patch": "SECRET"}, [])
        self.assertNotIn("SECRET", json.dumps(packet))
        self.assertIn("Fix the error", json.dumps(packet))

    def test_history_is_bounded(self):
        rows = [{"action": {"op": "read", "path": str(i)}, "result": {"text": "x" * 10000}} for i in range(15)]
        packet = repair.prompt({"problem_statement": "Fix"}, rows)
        self.assertLess(len(json.dumps(packet)), 25000)

    def test_fingerprint_is_stable(self):
        self.assertEqual(repair.fingerprint({"a": 1, "b": 2}), repair.fingerprint({"b": 2, "a": 1}))

    def test_path_and_exact_replacement(self):
        original = tools.ROOT
        with tempfile.TemporaryDirectory() as d:
            try:
                tools.ROOT = Path(d).resolve()
                (tools.ROOT / "file.py").write_text("alpha\nbeta\n", encoding="utf8")
                with self.assertRaises(ValueError):
                    tools.path_for("../outside")
                with self.assertRaises(ValueError):
                    tools.path_for(".git/config")
                tools.main({"op": "replace", "path": "file.py", "old": "alpha", "new": "gamma"})
                self.assertEqual((tools.ROOT / "file.py").read_text(encoding="utf8"), "gamma\nbeta\n")
                with self.assertRaises(ValueError):
                    tools.main({"op": "replace", "path": "file.py", "old": "absent", "new": "x"})
            finally:
                tools.ROOT = original

    def test_budget_and_images(self):
        self.assertEqual(repair.MAX_CALLS, 24)
        self.assertEqual(len(repair.IMAGES), 3)
        self.assertTrue(all("@sha256:" in x for x in repair.IMAGES.values()))


if __name__ == "__main__":
    unittest.main()
