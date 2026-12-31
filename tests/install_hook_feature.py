"""Isolated tests for optional Codex hooks feature activation."""
import json
from pathlib import Path
import runpy
import tempfile
import tomllib
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
HOOK = runpy.run_path(str(ROOT / "skills/amp/scripts/install_hook.py"))


class HookFeatureTests(unittest.TestCase):
    def test_enable_preserves_config_and_backs_up_once(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory) / ".codex"
            home.mkdir()
            config = home / "config.toml"
            original = b'# keep comment\r\n[features]\r\nhooks = false # disabled\r\nother = true\r\n[projects."example"]\r\ntrust_level = "trusted"\r\n'
            config.write_bytes(original)
            archive = HOOK["enable_hooks_feature"](home)
            self.assertEqual((archive / "config.toml").read_bytes(), original)
            self.assertEqual(config.read_bytes(), original.replace(b"hooks = false", b"hooks = true"))
            self.assertTrue(tomllib.loads(config.read_text())["features"]["hooks"])
            self.assertIsNone(HOOK["enable_hooks_feature"](home))
            self.assertEqual(len(list((home.parent / ".amp-backups").iterdir())), 1)

    def test_default_events_and_upgrade(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory) / ".codex"
            home.mkdir()
            path = home / "hooks.json"
            other = [{"hooks": [{"type": "command", "command": "custom"}]}]
            path.write_text(json.dumps({"hooks": {"Stop": other}}))
            HOOK["install"](home, "detect", enable_feature=True)
            saved = path.read_bytes()
            hooks = json.loads(saved)["hooks"]
            self.assertEqual(hooks.pop("Stop"), other)
            self.assertEqual(set(hooks), {"SessionStart", "SubagentStart", "UserPromptSubmit",
                                          "PreToolUse", "PostToolUse"})
            for event, groups in hooks.items():
                self.assertEqual(len(groups), 1)
                handler, = groups[0]["hooks"]
                self.assertEqual(handler["statusMessage"], "AMP " + event)
                self.assertIn("auto_amp.py" if event == "PostToolUse" else "thread_guard.py",
                              handler["command"])
            path.write_text(json.dumps({"hooks": {"Stop": other, "PostToolUse": hooks["PostToolUse"]}}))
            for _ in range(2):
                HOOK["install"](home, "detect", preserve_existing=True, enable_feature=True)
                self.assertEqual(path.read_bytes(), saved)

    def test_missing_feature_and_missing_config(self):
        for original in (None, b'[features]\nother = true\n[other]\nvalue = 2\n',
                         b'model = "example"\n'):
            with self.subTest(original=original), tempfile.TemporaryDirectory() as directory:
                home = Path(directory) / ".codex"
                home.mkdir()
                config = home / "config.toml"
                if original is not None:
                    config.write_bytes(original)
                backup = HOOK["enable_hooks_feature"](home)
                self.assertTrue(tomllib.loads(config.read_text())["features"]["hooks"])
                self.assertEqual(json.loads((backup / "manifest.json").read_text())["existed"], original is not None)

    def test_no_feature_and_preserved_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory) / ".codex"
            home.mkdir()
            config = home / "config.toml"
            config.write_text("[features]\nhooks = false\n")
            original = config.read_bytes()
            HOOK["install"](home, "all")
            hooks = (home / "hooks.json").read_bytes()
            self.assertEqual(config.read_bytes(), original)
            with self.assertRaisesRegex(ValueError, "all-project"):
                HOOK["install"](home, "detect", preserve_existing=True, enable_feature=True)
            self.assertEqual(config.read_bytes(), original)
            self.assertEqual((home / "hooks.json").read_bytes(), hooks)
            HOOK["enable_hooks_feature"](home)  # Explicitly enable the existing all-project scope.
            HOOK["install"](home, "detect", preserve_existing=True, enable_feature=True)
            self.assertEqual((home / "hooks.json").read_bytes(), hooks)
            self.assertTrue(tomllib.loads(config.read_text())["features"]["hooks"])

    def test_invalid_config_and_failed_replace_preserve_original(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory) / ".codex"
            home.mkdir()
            config = home / "config.toml"
            config.write_text("invalid = [")
            with self.assertRaises(ValueError):
                HOOK["enable_hooks_feature"](home)
            self.assertEqual(config.read_text(), "invalid = [")
            config.write_text("[features]\nhooks = false\n")
            original = config.read_bytes()
            with patch.object(Path, "replace", side_effect=OSError("fixture failure")):
                with self.assertRaises(OSError):
                    HOOK["enable_hooks_feature"](home)
            self.assertEqual(config.read_bytes(), original)
            self.assertFalse(list(home.glob(".amp-config-*")))


if __name__ == "__main__":
    unittest.main()
