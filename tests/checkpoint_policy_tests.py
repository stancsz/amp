"""Deterministic positive and negative controls for the offline policy model."""
import unittest
import json
import subprocess
import sys
from pathlib import Path
import contextlib
import io
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/amp/scripts"))
import checkpoint_policy as policy


class CheckpointPolicyTests(unittest.TestCase):
    def test_cli(self):
        request = dict(concern="recovery", input=dict(failures=2, remaining=1))
        p = subprocess.run([sys.executable, "-B", policy.__file__], input=json.dumps(request),
                           text=True, capture_output=True, timeout=10)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout), dict(action="consult", detail="strong"))
        p = subprocess.run([sys.executable, "-B", policy.__file__],
                           input='{"concern":"unknown","input":{}}', text=True,
                           capture_output=True, timeout=10)
        self.assertEqual(p.returncode, 2)

    def test_decomposition(self):
        rows = [dict(id="release", check="opens", deps=["build"]),
                dict(id="build", check="compiles")]
        self.assertEqual(policy.decomposition(rows), ("ready", ("build", "release")))
        self.assertEqual(policy.decomposition(rows[:1]), ("hold", "missing dependency"))
        rows[1]["deps"] = ["release"]
        self.assertEqual(policy.decomposition(rows), ("hold", "dependency cycle"))
        self.assertEqual(policy.decomposition([rows[0], rows[0]])[0], "hold")

    def test_delegated_taste(self):
        receipt = dict(status="completed", synthetic=False, dispatch_count=1, provider="codex",
                       served_model="gpt-6.3-astra", choice="B")
        self.assertEqual(policy.delegated_taste(["A", "B"], "A", receipt), ("deliver", "B"))
        for change in (dict(synthetic=True), dict(dispatch_count=2), dict(dispatch_count=True),
                       dict(provider=None), dict(status="uncertain"),
                       dict(served_model="gpt-6.2-sol"), dict(choice="C")):
            self.assertEqual(policy.delegated_taste(["A", "B"], "A", dict(receipt, **change))[0], "hold")
        self.assertEqual(policy.delegated_taste(["A"], "A", receipt)[0], "hold")
        override = dict(reason="preference", evidence="likes A", approved=True, choice="A")
        self.assertEqual(policy.delegated_taste(["A", "B"], "A", receipt, override)[0], "hold")
        override.update(reason="user", evidence="explicit correction")
        self.assertEqual(policy.delegated_taste(["A", "B"], "A", receipt, override), ("deliver", "A"))

    def test_commitment(self):
        method = dict(objective_order=["preserve rows"], technique="merge",
                      cross_check="compare", recovery="isolate duplicate")
        baseline = dict(version=2, check="compare rows")
        self.assertEqual(policy.commitment(method, baseline, 2), ("commit", "compare rows"))
        self.assertEqual(policy.commitment(method, baseline, 3)[0], "hold")
        self.assertEqual(policy.commitment(method, dict(check="compare rows"), None)[0], "hold")
        self.assertEqual(policy.commitment(method, dict(version=True, check="compare rows"), 1)[0], "hold")
        self.assertEqual(policy.commitment(dict(method, objective_order=[]), baseline, 2)[0], "hold")
        self.assertEqual(policy.commitment(None, baseline, 2)[0], "hold")

    def test_recovery(self):
        self.assertEqual(policy.recovery(paused=True, failures=2, remaining=1)[0], "stop")
        self.assertEqual(policy.recovery(authorized=False, failures=2, remaining=1)[0], "hold")
        self.assertEqual(policy.recovery(failures=1, minutes=14, symptoms=1)[0], "local")
        self.assertEqual(policy.recovery(minutes=15, remaining=0)[0], "hold")
        for event in (dict(material=True), dict(consequential=True), dict(failures=2, settled=True),
                      dict(failures=2, deciding_check=True), dict(symptoms=2, replacement=True),
                      dict(negligible=True), dict(minutes=15)):
            self.assertEqual(policy.recovery(**event, remaining=1), ("consult", "strong"))

    def test_acceptance(self):
        proof = {"export": dict(version=2, passed=True)}
        self.assertEqual(policy.acceptance(["export"], proof, 2)[0], "complete")
        self.assertEqual(policy.acceptance(["export"], proof, 3), ("continue", ("export",)))
        self.assertEqual(policy.acceptance(["export", "other"], proof, 2), ("continue", ("other",)))
        self.assertEqual(policy.acceptance(["export"], proof, 2, pending_receipt=True)[0], "hold")
        self.assertEqual(policy.acceptance(["export"], proof, 2, paused=True)[0], "stop")
        self.assertEqual(policy.acceptance([], proof, 2)[0], "hold")
        self.assertEqual(policy.acceptance(["export"], {"export": dict(passed=True)}, None)[0], "hold")
        self.assertEqual(policy.acceptance(["export"], {"export": dict(version=True, passed=True)}, 1)[0],
                         "continue")

    def test_checkpoint_sequence(self):
        packet = {
            "decomposition": dict(outcomes=[dict(id="export", check="opens")]),
            "delegated_taste": dict(options=["A", "B"], initial="A", receipt=dict(
                status="completed", synthetic=False, dispatch_count=1, provider="codex",
                served_model="gpt-6.3-astra", choice="B")),
            "commitment": dict(method=dict(objective_order=["export"], technique="merge",
                                            cross_check="compare", recovery="isolate"),
                               baseline=dict(version=1, check="opens"), version=1),
            "recovery": dict(settled=True),
            "acceptance": dict(required=["export"], proof={"export": dict(version=1, passed=True)}, version=1),
        }
        self.assertEqual(policy.checkpoint(packet)["status"], "ready")
        for kind in ("commitment", "acceptance"):
            changed = dict(packet, **{kind: dict(packet[kind], material=True)})
            assert policy.checkpoint(changed)["results"][kind] == dict(action="consult", detail="strong")
        import workspace
        with tempfile.TemporaryDirectory() as root:
            scratch = Path(root) / "SCRATCH.md"
            scratch.write_text("## Outcomes\n- [ ] export\n", encoding="utf8")
            path = Path(root) / "policy.json"
            path.write_text(json.dumps(packet), encoding="utf8")
            output = io.TextIOWrapper(io.BytesIO(), encoding="utf8", write_through=True)
            completed = subprocess.CompletedProcess([], 0, stdout=b'{"status":"verified"}')
            with contextlib.redirect_stdout(output), patch.object(workspace.subprocess, "run",
                                                                  return_value=completed) as verify:
                self.assertEqual(workspace.remaining(scratch, [], path), 0)
                verify.assert_called_once()
                verify.reset_mock()
                packet["recovery"] = dict(failures=2, remaining=1)
                path.write_text(json.dumps(packet), encoding="utf8")
                self.assertEqual(workspace.remaining(scratch, [], path), 1)
                verify.assert_not_called()
                packet["acceptance"]["required"] = ["other"]
                path.write_text(json.dumps(packet), encoding="utf8")
                self.assertEqual(workspace.remaining(scratch, [], path), 2)
                verify.assert_not_called()
        packet["recovery"] = dict(failures=2, remaining=1)
        result = policy.checkpoint(packet)
        self.assertEqual((result["status"], result["concern"]), ("pending", "recovery"))
        packet["recovery"] = dict(paused=True)
        self.assertEqual(policy.checkpoint(packet)["results"]["recovery"]["action"], "stop")
        with self.assertRaises(ValueError):
            policy.checkpoint({})


if __name__ == "__main__":
    unittest.main()
