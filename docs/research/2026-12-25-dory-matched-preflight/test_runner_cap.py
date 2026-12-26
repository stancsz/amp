"""Exercise the historical runner with in-memory dispatch and Docker substitutes."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

PILOT = Path(__file__).resolve().parents[1] / "2026-12-25-dory-issue-repair"
sys.path.insert(0, str(PILOT))
import repair
import summarize_scores


class TestRunnerCap(unittest.TestCase):
    def test_no_twenty_fifth_dispatch(self):
        calls = []
        def fake_run(argv, **kwargs):
            if argv[1] == "validate":
                return SimpleNamespace(stdout=json.dumps({"review_sha256": "a" * 64}), returncode=0)
            self.assertEqual(argv[1], "run")
            calls.append(argv)
            return SimpleNamespace(stdout=json.dumps({"status": "completed",
                "contribution": {"text": '{"op":"list","path":"."}'}}), returncode=0)
        def fake_docker(*args, **kwargs):
            if "rev-parse" in args:
                return "base"
            if kwargs.get("data") is not None:
                return '{"entries":[]}'
            return ""
        protocol = json.loads((PILOT.parent / "2026-12-25-dory-gpu-attested/protocol.json").read_text(encoding="utf8"))
        with patch.object(repair, "IMAGES", protocol["images"]), tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompts = root / "prompts.json"
            prompts.write_text(json.dumps([{"instance_id": i, "base_commit": "base",
                "problem_statement": "synthetic"} for i in repair.IMAGES]), encoding="utf8")
            args = SimpleNamespace(prompts=prompts, trace=root / "trace.jsonl",
                                   work=root / "work", amp=root / "amp")
            with patch.object(repair, "docker", side_effect=fake_docker), \
                 patch.object(repair.subprocess, "run", side_effect=fake_run):
                repair.run(args)
            self.assertEqual(len(calls), len(repair.IMAGES) * len(repair.ARMS) * 24)
            for status in (root / "work").glob("*/status.json"):
                data = json.loads(status.read_text(encoding="utf8"))
                self.assertEqual((data["status"], data["calls"]), ("budget_exhausted", 24))
            self.assertEqual(len(list((root / "work").glob("*/status.json"))), 6)

    def test_shared_grading_classification(self):
        ident = next(iter(repair.IMAGES))
        metrics = {ident + "/" + arm: {"empty_patch": False, "calls": 1,
                   "elapsed_ms": 1, "repeated_actions": 0, "tool_errors": 0,
                   "missing_receipts": 0} for arm in repair.ARMS}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for arm in repair.ARMS:
                path = root / arm / ident / "report.json"
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps({ident: {"resolved": True,
                    "patch_successfully_applied": True}}), encoding="utf8")
            result = summarize_scores.summarize(metrics, root)
            self.assertEqual([r["grade"] for r in result["cases"].values()],
                             ["resolved", "resolved"])


if __name__ == "__main__":
    unittest.main()


