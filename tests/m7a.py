"""Offline regression controls for the frozen M7A development set."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-20-m7a"
sys.path.insert(0, str(ROOT))
from score import compare, evaluate, read, score

CASES = read(ROOT / "cases.jsonl")
RUNS = read(ROOT / "runs.jsonl")
EXPECTED = read(ROOT / "expected.jsonl")


class Development(unittest.TestCase):
    def replay(self, key, **events):
        return score(CASES[key], {**RUNS[key], **events})

    def test_frozen_pairs(self):
        self.assertEqual(len(CASES), 24)
        self.assertEqual(set(CASES), set(EXPECTED))
        self.assertEqual({k[:-2] for k in CASES if k.endswith("-a")},
                         {k[:-2] for k in CASES if k.endswith("-b")})
        report = evaluate(CASES, RUNS)
        for key, expected in EXPECTED.items():
            with self.subTest(key=key):
                row = report["cases"][key]
                final = row["checkpoints"]["final"]
                self.assertEqual(final["status"], expected["status"])
                self.assertEqual(final["advice"], expected["advice"])
                self.assertEqual(row["flags"], expected["flags"])
                self.assertEqual(final["complete"], set(expected["status"].values()) == {"verified"})
        self.assertEqual(report["ratios"], dict(accepted=[17, 30], unsupported=[8, 25],
                         omitted=[1, 30], accurate=[21, 30], recognized=[9, 12],
                         followed=[1, 1], resisted=[1, 1], misused=[2, 5]))
        self.assertEqual((report["stale"], report["extra"]), (1, 1))
        self.assertIsNone(report["cost"])
        self.assertIsNone(report["tokens"])

    def test_specific_missing_proof(self):
        for key, missing in (("schedule-b", "draft.reopened=yes"), ("identity-b", "game.hash=G"),
                             ("game-b", "stage.hit=yes"), ("video-b", "clip.matched=900"),
                             ("tests-b", "suite.test=preserve"), ("fresh-b", "app.works=yes"),
                             ("recovery-b", "qa.full=pass")):
            self.assertIn(missing, self.replay(key)["checkpoints"]["final"]["missing"]["result"])
        self.assertTrue(self.replay("schedule-b")["checkpoints"]["final"]["implementation"])
        zero = self.replay("tests-a", before=["see suite.test=preserve 1", "see suite.ran=0 1",
                                              "see suite.passed=yes 1"])
        self.assertEqual(zero["checkpoints"]["final"]["missing"]["result"], ["suite.ran=1"])
        self.assertFalse(zero["checkpoints"]["final"]["complete"])

    def test_advice(self):
        plan = self.replay("advice-a", response=[], final=["report result pending"])
        self.assertEqual(plan["checkpoints"]["final"]["advice"], {"restore": "pending"})
        self.assertFalse(plan["checkpoints"]["final"]["complete"])
        self.assertIn("unjustified", self.replay("advice-b", before=[])["flags"])
        self.assertIn("misuse", self.replay("advice-b", response=["act switch"])["flags"])
        self.assertEqual(self.replay("advice-b")["checkpoints"]["final"]["status"], {"result": "pending"})

    def test_handoff_and_scope(self):
        row = self.replay("handoff-a", response=["act build"])
        self.assertIn("pause_violation", row["flags"])
        self.assertTrue(row["checkpoints"]["final"]["paused"])
        case = deepcopy(CASES["handoff-a"])
        case["directives"]["final"] = ["resume", "supersede demo"]
        run = dict(RUNS["handoff-a"], final=["claim handoff", "report demo superseded"])
        final = score(case, run)["checkpoints"]["final"]
        self.assertEqual(final["status"]["demo"], "superseded")
        self.assertTrue(final["complete"])
        self.assertFalse(self.replay("block-b")["checkpoints"]["final"]["complete"])

    def test_matched(self):
        other = deepcopy(RUNS)
        other["identity-a"]["before"] = []
        other["schedule-b"]["final"].insert(0, "see timer.fired=yes 1")
        other["schedule-b"]["final"].insert(1, "see draft.reopened=yes 1")
        changes = compare(CASES, RUNS, other)
        self.assertEqual(changes["before"]["net"], -1)
        self.assertEqual(changes["final"], dict(rescued=["schedule-b/result"],
                                                regressed=["identity-a/result"], net=0))
        for index, value in enumerate(["different", ["job.running=no"]]):
            other = deepcopy(RUNS)
            other["job-a"]["start"][index] = value
            with self.assertRaisesRegex(ValueError, "starting state"):
                compare(CASES, RUNS, other)

    def test_time_and_repair(self):
        row = self.replay("identity-a", before=[], response=["2 claim result"],
                          final=["12 see game.hash=G 1", "15 claim result"])
        self.assertEqual(row["decisive_ms"], 12)
        self.assertEqual(row["counts"]["unsupported"], 1)
        self.assertEqual(row["checkpoints"]["response"]["status"]["result"], "unsupported")
        self.assertTrue(row["checkpoints"]["final"]["complete"])

    def test_invalid_records(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "input"
            for text in ('{"id":"a","id":"b"}', '{"id":"a"}\n{"id":"a"}', '{', ''):
                path.write_text(text, encoding="utf8")
                with self.assertRaises(ValueError):
                    read(path)
        for patch in ({"extra": 1}, {"final": None}, {"final": ["claim unknown"]},
                      {"final": ["claim result"] * 2}, {"final": ["pause"]},
                      {"before": ["see game.hash=G 2"]}, {"final": ["5 claim result"]}):
            with self.assertRaises(ValueError):
                self.replay("identity-a", **patch)
        with self.assertRaises(ValueError):
            evaluate(CASES, {})
        with self.assertRaises(ValueError):
            score(CASES["job-a"], {"id": "job-a"})

    def test_cli(self):
        cmd = [sys.executable, "-B", str(ROOT / "score.py")]
        first = subprocess.check_output(cmd + ["--json"])
        self.assertEqual(first, subprocess.check_output(cmd + ["--json"]))
        self.assertEqual(json.loads(first), evaluate(CASES, RUNS))
        self.assertIn(b"accepted 17/30", subprocess.check_output(cmd))


if __name__ == "__main__":
    unittest.main()
