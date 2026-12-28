import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import grade_guided as g
sys.path.insert(0, str(g.HERE.parent / "2026-12-25-dory-bound-grading"))
import test_bound_grade as fixtures


class GuidedTests(unittest.TestCase):
    def setup_run(self, root, fault=None):
        pilot, _ = fixtures.fixture(root, fault)
        manifest_path = root / "manifest.json"
        manifest = g.gate.read(manifest_path)
        protocol = g.gate.read(pilot / "protocol.json")
        (root / "selection.json").write_text("{}", encoding="utf8")
        protocol.update(limits={"calls": 24, "timeout_ms": 120000, "total_calls": 144},
                        dataset_sha256=g.gate.sha(root / "dataset.json"),
                        selection_sha256=g.gate.sha(root / "selection.json"), images={})
        (root / "images.json").write_text("{}", encoding="utf8")
        (root / "grader-dataset.json").write_bytes((root / "dataset.json").read_bytes())
        (pilot / "protocol.json").write_text(json.dumps(protocol), encoding="utf8")
        digest = g.gate.sha(pilot / "protocol.json")
        manifest.update(protocol_sha256=digest, dataset={"path": "grader-dataset.json",
                        "sha256": protocol["dataset_sha256"]})
        manifest_path.write_text(json.dumps(manifest), encoding="utf8")
        return pilot, digest, manifest_path

    def test_full_and_partial(self):
        for partial in (False, True):
            with self.subTest(partial=partial), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                pilot, digest, path = self.setup_run(root)
                if partial:
                    manifest = g.gate.read(path)
                    removed = manifest["groups"].pop()
                    manifest["unavailable"] = [[removed["case"], removed["arm"]]]
                    path.write_text(json.dumps(manifest), encoding="utf8")
                invoke = Mock()
                with patch.object(g, "GUIDED", pilot), patch.object(g, "PROTOCOL_SHA", digest):
                    result = g.grade(path, root / "out", partial, invoke)
                self.assertEqual(invoke.call_count, 2)
                self.assertEqual(result["mode"], "partial" if partial else "full")
                self.assertEqual(len(result["paired_cases"]), 2 if partial else 3)
                self.assertEqual(len(result["unavailable"]), 1 if partial else 0)

    def test_invalid_never_invokes(self):
        for fault in ("protocol", "patch", "identity", "missing", "duplicate", "budget", "dataset", "model", "stale", "startup"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                pilot, digest, path = self.setup_run(root, fault)
                m = g.gate.read(path)
                if fault == "protocol":
                    m["protocol_sha256"] = "0" * 64
                elif fault == "patch":
                    (root / m["groups"][0]["patch"]["path"]).write_text("wrong", encoding="utf8")
                elif fault == "identity":
                    m["groups"][0]["run_id"] = "old"
                elif fault == "missing":
                    m["groups"].pop()
                elif fault == "duplicate":
                    m["groups"].append(m["groups"][0])
                elif fault == "budget":
                    m["calls_per_arm"] = 25
                elif fault == "dataset":
                    (root / "grader-dataset.json").write_text("wrong", encoding="utf8")
                path.write_text(json.dumps(m), encoding="utf8")
                invoke = Mock()
                with patch.object(g, "GUIDED", pilot), patch.object(g, "PROTOCOL_SHA", digest):
                    with self.assertRaises((ValueError, OSError, KeyError)):
                        g.grade(path, root / "out", False, invoke)
                invoke.assert_not_called()
                self.assertFalse((root / "out").exists())


if __name__ == "__main__":
    unittest.main()

