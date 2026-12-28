import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import retrieve


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        (self.root / "cache_reader.py").write_text(
            "def invalidate_cache_entry(key):\n    return key\n", encoding="utf8")
        (self.root / "other.py").write_text("def sum_values(items):\n    return items\n", encoding="utf8")
        (self.root / "untracked.py").write_text("invalidate_cache_entry " * 50, encoding="utf8")
        subprocess.run(["git", "add", "cache_reader.py", "other.py"], cwd=self.root, check=True)

    def test_rank_and_repeat(self):
        a = retrieve.retrieve(self.root, "invalidate_cache_entry fails for cache key")
        self.assertEqual(a[0]["path"], "cache_reader.py")
        self.assertEqual(a, retrieve.retrieve(self.root, "invalidate_cache_entry fails for cache key"))
        self.assertNotIn("untracked.py", json.dumps(a))

    def test_empty_query_and_bounds(self):
        self.assertEqual(retrieve.retrieve(self.root, "the and of"), [])
        rows = retrieve.retrieve(self.root, "cache key")
        self.assertLessEqual(len(rows), 3)
        self.assertTrue(all(len(r["snippet"]) <= 2800 for r in rows))

    def test_augment_preserves_issue(self):
        original = {"problem_statement": "broken cache"}
        self.assertIn("broken cache", retrieve.augment(original, [])["problem_statement"])
        self.assertEqual(original["problem_statement"], "broken cache")


if __name__ == "__main__":
    unittest.main()
