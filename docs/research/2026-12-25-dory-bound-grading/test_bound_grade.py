import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import bound_grade as b


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf8")
    return b.sha(path)


def fixture(root, fault=None):
    pilot = root / "pilot"
    pilot.mkdir()
    cases = ["one", "two", "three"]
    prompts = write(root / "prompts.json", [{"instance_id": i} for i in cases])
    write(pilot / "protocol.json", {"eligible": cases, "files": {}, "prompts_sha256": prompts, "limits": {"calls": 24}})
    now = datetime.now(timezone.utc)
    start, end = (now - timedelta(minutes=2)).isoformat(), (now - timedelta(minutes=1)).isoformat()
    dataset = root / "dataset.json"
    dataset_hash = write(dataset, [])
    write(pilot / "images.json", {})
    manifest = {"dataset": {"path": dataset.name, "sha256": dataset_hash}, "run_id": "fixture-run", "started": start, "ended": end, "cases": cases,
                "prompts_sha256": prompts, "protocol_sha256": b.sha(pilot / "protocol.json"),
                "calls_per_arm": 24, "groups": []}
    predictions = {}
    for arm in ("dory", "luna"):
        preds = []
        for ident in cases:
            key = ident + "-" + arm
            model = b.DORY if arm == "dory" else "gpt-6-luna"
            route = b.ROUTE if arm == "dory" else b.LUNA_ROUTE
            row = {"id": ident, "arm": arm, "step": 0, "packet_sha256": "a"*64,
                   "status": "completed", "receipt": {"dispatch_count": 1, "synthetic": False,
                   "served_model": "dory2:bf16" if arm == "dory" else model}}
            trace = root / (key + ".jsonl")
            trace.write_text(json.dumps(row) + "\n", encoding="utf8")
            patchfile = root / (key + ".patch")
            patchfile.write_text("patch " + key, encoding="utf8")
            capture = {"run_id": "fixture-run", "case": ident, "arm": arm,
                       "captured_at": start, "sha256": b.DORY, "architecture": "dory2",
                       "loops": 4, "route": route, "served_model": "gpt-6-luna", "provider": "codex",
                       "receipts": [{"run_id": "fixture-run", "case": ident, "arm": arm,
                         "route": route, "model": model, "packet_sha256": "a"*64, "captured_at": start}]}
            if ident == "one" and arm == "dory":
                if fault == "model":
                    capture["sha256"] = "3e4cb141"
                if fault == "stale":
                    capture["captured_at"] = (now - timedelta(days=1)).isoformat()
                if fault == "binding":
                    capture["run_id"] = "old-run"
                if fault == "receipt":
                    capture["receipts"][0]["model"] = "qwen3"
            log = root / (key + ".runtime")
            identity = {k: capture.get(k) for k in (
                ("sha256", "architecture", "loops", "route") if arm == "dory"
                else ("served_model", "provider", "route"))}
            observed = {"run_id": "fixture-run", "case": ident, "arm": arm,
                 "captured_at": start, "identity": identity, "receipts": capture["receipts"]}
            if arm == "dory":
                server = root / (key + ".server")
                server.write_text("general.architecture str = dory2\ndory2.num_loops u32 = 4\nmodel loaded", encoding="utf8")
                guard = root / (key + ".guard")
                gh = write(guard, {"sha256": b.DORY, "metadata": {"general.architecture": "dory2", "dory2.num_loops": 4}})
                if fault == "startup" and ident == "one":
                    server.write_text("general.architecture str = qwen3\nmodel loaded", encoding="utf8")
                observed["startup_evidence"] = {"server_log": {"path": server.name, "sha256": b.sha(server)},
                                                 "gguf_guard": {"path": guard.name, "sha256": gh}}
            loghash = write(log, observed)
            capture["runtime_log"] = {"path": log.name, "sha256": loghash}
            cp = root / (key + ".capture")
            ch = write(cp, capture)
            att = {"run_id": "fixture-run", "case": ident, "arm": arm, "captured_at": start,
                   "trace_sha256": b.sha(trace), "patch_sha256": b.sha(patchfile),
                   "capture": {"path": cp.name, "sha256": ch}}
            ap = root / (key + ".att")
            ah = write(ap, att)
            manifest["groups"].append({"run_id": "fixture-run", "case": ident, "arm": arm,
                "started": start, "ended": end, "trace": {"path": trace.name, "sha256": b.sha(trace)},
                "patch": {"path": patchfile.name, "sha256": b.sha(patchfile)},
                "attestation": {"path": ap.name, "sha256": ah}})
            preds.append({"instance_id": ident, "model_name_or_path": arm,
                          "model_patch": patchfile.read_text(encoding="utf8")})
        pp = root / (arm + ".predictions")
        pp.write_text("".join(json.dumps(p) + "\n" for p in preds), encoding="utf8")
        predictions[arm] = pp
    write(root / "manifest.json", manifest)
    return pilot, predictions


class TestBoundGrade(unittest.TestCase):
    def test_matching_calls_grader_for_both_arms(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pilot, predictions = fixture(root)
            invoke = Mock()
            with patch.object(b, "PILOT", pilot):
                b.guarded_grade(root / "manifest.json", predictions, [], invoke)
            self.assertEqual(invoke.call_count, 2)
            self.assertEqual([c.args[0][4] for c in invoke.call_args_list],
                             ["--run_id", "--run_id"])

    def test_wrong_stale_missing_and_mismatched_never_grade(self):
        for fault in ("model", "stale", "binding", "receipt", "startup", "missing", "patch"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                pilot, predictions = fixture(root, fault)
                if fault == "missing":
                    (root / "one-dory.capture").unlink()
                if fault == "patch":
                    predictions["dory"].write_text("", encoding="utf8")
                invoke = Mock()
                with patch.object(b, "PILOT", pilot):
                    with self.assertRaises((ValueError, OSError, KeyError)):
                        b.guarded_grade(root / "manifest.json", predictions, [], invoke)
                invoke.assert_not_called()


if __name__ == "__main__":
    unittest.main()





