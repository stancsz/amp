"""Regression coverage for sandbox-safe private notes."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

scripts = Path(__file__).resolve().parents[1] / "skills/amp/scripts"
sys.path.insert(0, str(scripts))
import workspace


class PrivateNotes(unittest.TestCase):
    def test_default_and_override(self):
        with tempfile.TemporaryDirectory(prefix="amp space ") as directory:
            project = Path(directory).resolve()
            with patch.dict(os.environ, {"AMP_NOTES_DIR": ""}), \
                 patch.object(Path, "home", side_effect=AssertionError("home accessed")):
                base = workspace.notes_base(project)
                self.assertEqual(base, project / ".amp/private-notes")
                memory, scratch = workspace.scaffold(project, "task", base)
                memory.write_text("preserved", encoding="utf8")
                scratch.write_text(scratch.read_text(encoding="utf8").replace(
                    "## Outcomes\n", "## Outcomes\n- [x] works | checked\n"), encoding="utf8")
                self.assertEqual(workspace.scaffold(project, "task", base), (memory, scratch))
                self.assertEqual(memory.read_text(encoding="utf8"), "preserved")
                self.assertEqual(workspace.remaining(scratch), 2)  # Decisions are still required.
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
            subprocess.run(["git", "init", "-q", str(project)], check=True, env=env)
            for path in (memory, scratch):
                self.assertEqual(subprocess.run(["git", "check-ignore", "-q", str(path)],
                                                cwd=project, env=env).returncode, 0)
            with patch.dict(os.environ, {"AMP_NOTES_DIR": "legacy notes"}):
                self.assertEqual(workspace.notes_base(project), project / "legacy notes")
                old = workspace.scaffold(project, "old", workspace.notes_base(project))
                old[1].write_text("legacy", encoding="utf8")
                self.assertEqual(workspace.scaffold(project, "old", workspace.notes_base(project)), old)
                self.assertEqual(old[1].read_text(encoding="utf8"), "legacy")


if __name__ == "__main__":
    unittest.main()
