import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import path_tool


class PathFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        (self.root / "package").mkdir()
        (self.root / "package" / "reader.py").write_text("secret content", encoding="utf8")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)

    def test_missing_path_suggests_existing_without_contents(self):
        result = path_tool.enrich({"op": "read", "path": "package/readr.py"},
                                  {"error": "FileNotFoundError"}, self.root)
        self.assertIn("package/reader.py", result["path_suggestions"])
        self.assertNotIn("secret content", json.dumps(result))

    def test_existing_and_created_paths_unchanged(self):
        result = {"updated": "package/new.py"}
        (self.root / "package" / "new.py").touch()
        self.assertEqual(path_tool.enrich({"op": "create", "path": "package/new.py"},
                                          result.copy(), self.root), result)

    def test_outside_and_git_paths_never_suggest(self):
        for path in ("../outside", ".git/config", str(self.root.parent / "outside")):
            result = {"error": "ValueError"}
            self.assertEqual(path_tool.enrich({"op": "read", "path": path}, result.copy(), self.root), result)

    def test_test_selector_uses_file_part(self):
        result = path_tool.enrich({"op": "test", "path": "package/readr.py::test_x"},
                                  {"error": "FileNotFoundError"}, self.root)
        self.assertIn("package/reader.py", result["path_suggestions"])


if __name__ == "__main__":
    unittest.main()
