"""Offline integration. Supply the freshly built Evo executable as argv[1]."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from recovery_benchmark import run

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/amp/scripts"
sys.path.insert(0, str(SCRIPTS))
from workspace import scaffold

EVO = Path(sys.argv.pop(1)).resolve(strict=True)
TRIGGER = dict(operation="test", symptom="empty", condition="exact")


def case(number, other=False, conflict=False):
    expected = f"passed-{number}"
    src = dict(incident=f"incident-{number}", diagnostic="list_tests", failed="run_filter",
               trigger=TRIGGER, expected=expected, control="preserved")
    observed = dict(before="empty", retry="empty", after=expected, control="preserved")
    if other:
        src["observed_trigger"] = dict(TRIGGER, condition="disabled")
    if other or conflict:
        observed.update(after="empty", alternative=expected)
    return dict(input=src, output=observed)


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / "project"
        self.root.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        EVO_HOME=str(self.home / "wrong"), EVO_PYTHON=sys.executable,
                        PATH=str(EVO.parent) + os.pathsep + os.environ["PATH"])

    def invoke(self, event=None, condition="exact", task="initial", code=0, extra=(),
               operation="test", symptom="empty", enabled=True):
        _, scratch = scaffold(self.root, task, self.home / ".codex/project-notes")
        mode = ["--record-recovery"] if event else ["--lesson", operation, symptom, condition]
        if not enabled:
            mode = []
        p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "consult.py"), str(scratch),
                            "--failures", "1", *mode, *extra], cwd=self.root, env=self.env,
                           input=json.dumps(event), capture_output=True, encoding="utf8")
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        self.assertFalse((self.home / "wrong").exists())
        return json.loads(p.stdout)

    def test_replay(self):
        def replay_arm(enabled):
            def lookup(condition, operation="test", symptom="empty"):
                return self.invoke(condition=condition, task="fresh", operation=operation,
                                   symptom=symptom, enabled=enabled).get("lesson")
            return run(lookup)

        baseline = replay_arm(False)
        self.assertIsNone(self.invoke()["lesson"])
        self.assertEqual(self.invoke(case(1))["lesson"]["status"], "hypothesis")
        self.assertEqual(self.invoke(task="next")["lesson"]["evidence"], 1)
        self.assertIsNone(self.invoke(condition="disabled")["lesson"])
        replay = case(1)
        replay["input"]["incident"] = "renamed"
        self.assertEqual(self.invoke(replay)["lesson"]["evidence"], 1)
        same = case(2)
        same["input"]["incident"] = "incident-1"
        self.assertEqual(self.invoke(same)["lesson"]["evidence"], 1)
        self.assertEqual(self.invoke(case(2))["lesson"]["status"], "hypothesis")
        self.assertEqual(self.invoke(case(3, other=True))["lesson"]["status"], "priority")
        candidate = replay_arm(True)
        print(json.dumps(dict(off=baseline, on=candidate)))
        self.assertEqual([r["repeats"] for r in baseline.values()], [0, 1, 0, 1, 0])
        self.assertEqual([r["repeats"] for r in candidate.values()], [0, 0, 0, 1, 0])
        for arm in (baseline, candidate):
            self.assertEqual([r["recovered"] for r in arm.values()], [True, True, True, False, True])
        self.assertEqual(candidate["lookalike"]["first"], "enable_suite")
        self.assertEqual(self.invoke(code=2, extra=["--minutes", "15"])["action"],
                         "consult-before-edit")
        first = self.root
        self.root = self.home / "second"
        self.root.mkdir()
        self.assertIsNone(self.invoke()["lesson"])
        self.root = first
        self.assertIsNone(self.invoke(case(4, conflict=True))["lesson"])
        self.assertIsNone(self.invoke()["lesson"])

    def test_failed_checks(self):
        for change in [dict(control="regressed"), dict(after="empty"), dict(retry="changed")]:
            invalid = case(1)
            invalid["output"].update(change)
            self.assertTrue(self.invoke(invalid, code=3)["lesson_unavailable"])
        self.assertIsNone(self.invoke()["lesson"])
        self.env["PATH"] = str(self.home)
        result = self.invoke(code=2, extra=["--minutes", "15"])
        self.assertEqual(result["action"], "consult-before-edit")
        self.assertTrue(result["lesson_unavailable"])

    def test_first_diagnostic_and_guide(self):
        event = case(1)
        del event["input"]["failed"], event["output"]["retry"]
        self.assertEqual(self.invoke(event)["lesson"]["failed"], [])
        guide = [EVO, "ask", SCRIPTS.parent, "--find", "recover", "--budget"]
        result = subprocess.run([*guide, "65536"], env=self.env, capture_output=True,
                                check=True, encoding="utf8")
        self.assertIn("Recover without extending", result.stdout)
        self.assertNotIn("list_tests", result.stdout)
        small = subprocess.run([*guide, "1"], env=self.env, capture_output=True)
        self.assertNotEqual(small.returncode, 0)
        self.assertEqual(self.invoke()["lesson"]["status"], "hypothesis")


if __name__ == "__main__":
    unittest.main()
