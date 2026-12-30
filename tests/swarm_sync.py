"""Offline tests for staged Swarm skill synchronization."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SYNC = runpy.run_path(str(ROOT / "tools/sync_swarm_skill.py"))


class SyncTests(unittest.TestCase):
    def test_scaffold_guidance_survives_staged_sync(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory).resolve()
            skill = self.fixture(home)
            changes = SYNC["plan"](home)
            SYNC["apply"](home, changes)
            entry = (skill / "SKILL.md").read_text(encoding="utf8")
            guide = (home / ".agents/skills/amp-swarm/SKILL.md").read_text(encoding="utf8")
            self.assertIn("$amp-swarm", entry)
            self.assertFalse((skill / "references/swarm.md").exists())
            self.assertIn("## Scaffold a team", guide)
            self.assertIn("separate run request", guide)
            self.assertIn("one owner", guide)
            self.assertIn("acknowledgment", guide)
            self.assertIn("Reconcile uncertain", guide)

    def fixture(self, home):
        skill = home / ".agents/skills/amp"
        (skill / "references").mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "# amp\n\n## AMP Swarm\nold\n\n## Swarm intents\nold\n\n## Custom\nkeep me\n", encoding="utf8")
        (skill / "references/swarm.md").write_text(
            "# Swarm\n\n## Codex runtime approval\nold\n\n"
            "## Establish authority and capabilities\ncustom guide\n", encoding="utf8")
        return skill

    def test_preview_and_backup_preserve_unrelated_sections(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory).resolve()
            skill = self.fixture(home)
            original = (skill / "SKILL.md").read_bytes()
            changes = SYNC["plan"](home)
            self.assertEqual((skill / "SKILL.md").read_bytes(), original)
            archive = SYNC["apply"](home, changes)
            self.assertIn("keep me", (skill / "SKILL.md").read_text(encoding="utf8"))
            self.assertIn("lease", (home / ".agents/skills/amp-swarm/SKILL.md").read_text(encoding="utf8"))
            saved = archive / "files" / (skill / "references/swarm.md").relative_to(home)
            self.assertIn("custom guide", saved.read_text(encoding="utf8"))
            self.assertEqual((archive / "files" / (skill / "SKILL.md").relative_to(home)).read_bytes(), original)
            self.assertTrue(json.loads((archive / "manifest.json").read_text(encoding="utf8")))
            for path, content in changes.items():
                self.assertEqual(path.read_bytes() if path.exists() else None, content)

    def test_failed_write_rolls_back(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory).resolve()
            skill = self.fixture(home)
            original = (skill / "SKILL.md").read_bytes()
            changes = SYNC["plan"](home)
            import os
            replace = os.replace
            count = 0
            def fail_second(src, dst):
                nonlocal count
                count += 1
                if count == 2:
                    raise OSError("fixture failure")
                return replace(src, dst)
            with patch("os.replace", side_effect=fail_second):
                with self.assertRaises(OSError):
                    SYNC["apply"](home, changes)
            self.assertEqual((skill / "SKILL.md").read_bytes(), original)

    def test_custom_sibling_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory).resolve()
            skill = self.fixture(home)
            sibling = home / ".agents/skills/amp-swarm/SKILL.md"
            sibling.parent.mkdir()
            body = SYNC["LEGACY_SIBLING_BODY"]
            customized = f"---\nname: amp-swarm\ndescription: legacy\n---\n# AMP Swarm\n{body}\n\nKeep this custom rule.\n"
            sibling.write_text(customized, encoding="utf8")
            original = (skill / "SKILL.md").read_bytes()
            with self.assertRaisesRegex(ValueError, "Customized sibling"):
                SYNC["plan"](home)
            self.assertEqual(sibling.read_text(encoding="utf8"), customized)
            self.assertEqual((skill / "SKILL.md").read_bytes(), original)
            sibling.write_text(f"---\nname: amp-swarm\ndescription: legacy\n---\n# AMP Swarm\n{body}\n", encoding="utf8")
            changes = SYNC["plan"](home)
            archive = SYNC["apply"](home, changes)
            saved = archive / "files" / sibling.relative_to(home)
            self.assertIn(body, saved.read_text(encoding="utf8"))
            self.assertEqual(sibling.read_bytes(), (ROOT / "skills/amp-swarm/SKILL.md").read_bytes())
            SYNC["plan"](home)  # Exact current content is accepted.


if __name__ == "__main__":
    unittest.main()
