import contextlib
import io
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import provider_setup as setup


class ProviderSetupTests(unittest.TestCase):
    def test_presets_and_independent_tiers(self):
        original = "OTHER=secret\nAMP_STRONG_MODEL=keep\n"
        for provider in setup.PRESETS:
            updated = setup.plan(original, provider, "routine")
            values = setup.entries(updated)
            self.assertEqual(values["AMP_ROUTINE_PROVIDER"], provider)
            self.assertEqual(values["AMP_STRONG_MODEL"], "keep")
            self.assertEqual(values["OTHER"], "secret")
        self.assertEqual(setup.entries(setup.plan("", "gemini-api", "both"))["AMP_STRONG_MODEL"], "gemini-4-carbon")

    def test_mask_and_process_precedence(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            setup.status("OPENAI_API_KEY=secret\nAMP_ROUTINE_API_KEY=secret\n", {"OPENAI_API_KEY": "process-secret", "AMP_ROUTINE_MODEL": "override"})
        self.assertNotIn("secret", out.getvalue())
        self.assertIn("override (process override)", out.getvalue())

    def test_protect_credentials_and_invalid_models(self):
        for original in ("AMP_ROUTINE_API_KEY=secret\n", "AMP_ROUTINE_BASE_URL=https://example.com\n"):
            with self.assertRaises(ValueError):
                setup.plan(original, "codex", "routine")
        with self.assertRaises(ValueError):
            setup.plan("", "gemini-api", "both", "unknown")
        with self.assertRaises(ValueError):
            setup.plan("", "antigravity-cli", "both", "vendor/model")
        with self.assertRaises(ValueError):
            setup.plan("", "antigravity-cli", "both", effort="low")

    def test_cli_save_and_repeat(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text("OTHER=preserved\n", encoding="utf-8")
            command = [sys.executable, "-B", setup.__file__, "--env-file", str(path),
                       "use", "gemini-api", "--tier", "strong"]
            first = subprocess.run(command, capture_output=True, text=True, check=True)
            second = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertIn("Saved provider settings", first.stdout)
            self.assertIn("No changes", second.stdout)
            self.assertEqual(len(list(Path(directory).glob(".env.backup-*"))), 1)
            self.assertEqual(setup.entries(path.read_text(encoding="utf-8"))["OTHER"], "preserved")

    def test_backup_and_noop(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            original = "\ufeffOTHER=secret\r\nAMP_ROUTINE_MODEL=old\r\n"
            path.write_bytes(original.encode())
            updated = setup.plan(original, "codex", "routine")
            self.assertEqual(setup.entries(updated)["AMP_ROUTINE_MODEL"], "gpt-6.2-sol")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(setup.save(path, original, updated))
                self.assertFalse(setup.save(path, updated, updated))
            backups = list(Path(directory).glob(".env.backup-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), original.encode())
            self.assertIn("OTHER=secret", path.read_text(encoding="utf-8"))

    def test_dry_run_never_creates_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            argv = ["provider_setup", "--env-file", str(path), "use", "openrouter", "--dry-run"]
            with patch.object(sys, "argv", argv), patch.dict(os.environ, {}, clear=True), patch.object(Path, "home", return_value=Path(directory)), contextlib.redirect_stdout(io.StringIO()):
                setup.main()
            self.assertFalse(path.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
