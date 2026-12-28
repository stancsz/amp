"""Offline tests for the optional Astra compaction setup."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import cost_setup as cost

NOW = datetime(2026, 12, 25, 23, tzinfo=timezone.utc)


def stock(stamp=NOW):
    return {
        "fetched_at": stamp.isoformat(),
        "models": [
            {"slug": "gpt-6.3-astra", "context_window": 272000},
            {"slug": "gpt-future-astra", "auto_compact_token_limit": 120000},
            {"slug": "gpt-6-luna", "context_window": 272000},
            {"slug": "other", "auto_compact_token_limit": 90000},
        ],
    }


class CostTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        self.cache = self.home / "models_cache.json"
        self.config = self.home / "config.toml"
        self.catalog = self.home / cost.CATALOG
        self.cache.write_text(json.dumps(stock()), encoding="utf-8")
        self.config.write_bytes(b'model = "gpt-6.3-astra"\r\n'
                                b'model_auto_compact_token_limit = 160000\r\n'
                                b'[features]\r\nexample = true\r\n')

    def run_setup(self, **kwargs):
        return cost.run(self.home, "fake-codex", now=NOW,
                        verifier=lambda *args: None, **kwargs)

    def test_preview_and_apply_preserve_other_settings(self):
        original = self.config.read_bytes()
        self.run_setup(remove_global=True)
        self.assertEqual(self.config.read_bytes(), original)
        self.assertFalse(self.catalog.exists())
        with self.assertRaisesRegex(ValueError, "global compaction"):
            self.run_setup(apply=True)
        self.run_setup(apply=True, remove_global=True)
        config = cost.parse_config(self.config.read_bytes())
        self.assertEqual(config["features"], {"example": True})
        self.assertNotIn("model_auto_compact_token_limit", config)
        self.assertEqual(Path(config["model_catalog_json"]), self.catalog)
        self.assertIn(b'[features]\r\nexample = true\r\n', self.config.read_bytes())
        models = cost.model_map(json.loads(self.catalog.read_bytes()))
        self.assertEqual(models["gpt-6.3-astra"]["auto_compact_token_limit"], 64000)
        self.assertEqual(models["gpt-future-astra"]["auto_compact_token_limit"], 64000)
        self.assertNotIn("auto_compact_token_limit", models["gpt-6-luna"])
        self.assertEqual(models["other"]["auto_compact_token_limit"], 90000)
        self.assertEqual(next(self.home.glob("cost-setup-backup-*/config.toml")).read_bytes(), original)
        self.assertIn("No changes", self.run_setup(refresh=True))

    def test_refresh_never_enables_or_replaces_custom(self):
        with self.assertRaisesRegex(ValueError, "not configured"):
            self.run_setup(refresh=True)
        self.config.write_text('model_catalog_json = "custom.json"\n', encoding="utf-8")
        for mode in ({"apply": True}, {"refresh": True}):
            with self.assertRaises(ValueError):
                self.run_setup(**mode)
        self.assertFalse(self.catalog.exists())

    def test_stale_invalid_and_future_cache_fail_closed(self):
        for stamp in (NOW - timedelta(days=8), NOW + timedelta(hours=1)):
            with self.assertRaisesRegex(ValueError, "stale"):
                cost.make_catalog(stock(stamp), NOW, timedelta(days=7))
        for cache in ({}, {"fetched_at": "bad"}, {"fetched_at": NOW.isoformat(), "models": []}):
            with self.assertRaises(ValueError):
                cost.make_catalog(cache, NOW, timedelta(days=7))
        duplicate = stock()
        duplicate["models"].append(duplicate["models"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            cost.make_catalog(duplicate, NOW, timedelta(days=7))

    def test_refresh_uses_new_stock_and_keeps_config(self):
        self.run_setup(apply=True, remove_global=True)
        config = self.config.read_bytes()
        updated = stock()
        updated["models"].append({"slug": "another-model", "field": 3})
        self.cache.write_text(json.dumps(updated), encoding="utf-8")
        self.run_setup(refresh=True)
        self.assertEqual(self.config.read_bytes(), config)
        self.assertIn("another-model", cost.model_map(json.loads(self.catalog.read_bytes())))

    def test_concurrent_edit_and_failed_verification_do_not_write(self):
        original = self.config.read_bytes()
        def fail(*args):
            raise ValueError("readback failed")
        with self.assertRaisesRegex(ValueError, "readback failed"):
            cost.run(self.home, "fake", apply=True, remove_global=True, now=NOW, verifier=fail)
        self.assertEqual(self.config.read_bytes(), original)
        self.assertFalse(self.catalog.exists())
        def edit(*args):
            self.config.write_bytes(b'model = "changed"\n')
        with self.assertRaisesRegex(ValueError, "changed during validation"):
            cost.run(self.home, "fake", apply=True, remove_global=True, now=NOW, verifier=edit)
        self.assertEqual(self.config.read_bytes(), b'model = "changed"\n')
        self.assertFalse(self.catalog.exists())

    def test_rollback_restores_catalog_on_config_write_failure(self):
        self.run_setup(apply=True, remove_global=True)
        original = self.catalog.read_bytes()
        config = self.config.read_bytes()
        updated = stock()
        updated["models"].append({"slug": "new-model"})
        self.cache.write_text(json.dumps(updated), encoding="utf-8")
        write = cost.atomic_write
        def fail_config(path, data):
            if path == self.config:
                raise OSError("injected")
            write(path, data)
        # Force a config edit in the same transaction to exercise rollback.
        self.config.write_bytes(config + b'\n[extra]\nvalue = true\n')
        with patch.object(cost, "atomic_write", side_effect=fail_config):
            with self.assertRaisesRegex(OSError, "injected"):
                cost.transact([(self.catalog, original, b"new"), (self.config, self.config.read_bytes(), b"changed")])
        self.assertEqual(self.catalog.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
