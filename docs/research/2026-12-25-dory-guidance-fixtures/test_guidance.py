import tempfile
from pathlib import Path
import unittest

from guidance import dispatch_category, repo_path


class GuidanceTests(unittest.TestCase):
    def test_dispatch_allowlist(self):
        self.assertEqual(dispatch_category({"status": "failed", "code": "provider_failure"}, 5),
                         {"status": "failed", "code": "provider_failure", "exit_code": 5})
        result = dispatch_category({"status": "secret", "code": "token secret",
                                    "stderr": "private"}, 5)
        self.assertEqual(result, {"status": "unknown", "code": "unclassified", "exit_code": 5})
        self.assertEqual(dispatch_category(None, -9)["exit_code"], None)
        self.assertEqual(dispatch_category({"status": [], "code": {}}, True)["status"], "unknown")

    def test_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for value in (".", "src/module.py", "tests/test_module.py"):
                path, hint = repo_path(root, value)
                self.assertIsNotNone(path)
                self.assertIsNone(hint)
            for value in ("/", "/repo", "C:/repo", "C:relative", "../outside",
                          "src/../../outside", ".git/config", "src\\module.py", "", None):
                path, hint = repo_path(root, value)
                self.assertIsNone(path)
                self.assertEqual(hint, "Use a repository-relative path such as src/module.py.")

    def test_symlink_escape_when_available(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "repo"
            root.mkdir()
            try:
                (root / "escape").symlink_to(Path(folder), target_is_directory=True)
            except OSError:
                self.skipTest("symlink creation unavailable")
            self.assertIsNone(repo_path(root, "escape/file")[0])


if __name__ == "__main__":
    unittest.main()
