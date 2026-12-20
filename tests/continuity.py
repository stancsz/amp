"""Cross-process replay and mutation controls. No provider access."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(os.environ.get("AMP_BIN", ROOT / "target/debug/amp")).resolve()
if os.name == "nt":
    BIN = BIN.with_suffix(".exe")
FROZEN = ROOT / "docs/research/2026-12-20-m7a"
sys.path.insert(0, str(FROZEN))
import score


class Journal:
    def __init__(self, path):
        self.path = path
        self.seq = 0

    def call(self, entry=None, error=None):
        args = [BIN, "task", "show" if entry is None else "append", self.path]
        if entry is not None:
            args.extend(["--request", "-"])
        result = subprocess.run(args, input=json.dumps(entry).encode(), capture_output=True)
        obj = json.loads(result.stdout)
        if error:
            if result.returncode != 2 or obj.get("reason") != error:
                raise AssertionError((error, entry, obj))
        elif result.returncode != 0:
            raise AssertionError((entry, obj))
        else:
            self.seq = obj["seq"]
        return obj

    def add(self, kind, error=None, **fields):
        return self.call(dict(seq=self.seq + 1, event=dict(kind=kind, **fields)), error)

    def start(self, goals=None, objective="Verify ordered export"):
        return self.add("start", objective=objective, outcomes=[
            dict(id=k, checks=v) for k, v in (goals or {"export": ["app.ready=yes", "file.opens=yes"]}).items()])

    def see(self, fact, version=1, error=None):
        return self.add("observe", fact=fact, version=version, source="independent test", error=error)


class Continuity(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.j = Journal(Path(folder.name) / "private.jsonl")
        self.j.start()

    def test_restart(self):
        state = self.j.see("app.ready=yes")
        self.assertEqual(state, Journal(self.j.path).call())
        self.assertEqual(state["next"]["check"], "file.opens=yes")

    def test_method_survives_but_cannot_verify(self):
        method = dict(outcome="export", objective_order=["preserve rows", "minimize writes"],
                      technique="merge by id", cross_check="reopen and diff unrelated rows",
                      recovery="replay one duplicate ID")
        self.j.add("method", **method)
        state = Journal(self.j.path).call()
        self.assertEqual(state["methods"]["export"], dict(kind="method", **method))
        self.assertEqual(state["accepted"], 0)
        self.j.add("method", **dict(method, objective_order=[]), error="invalid_transition")

    def test_out_of_order(self):
        self.j.see("file.opens=yes")
        self.assertEqual(self.j.see("app.ready=yes")["decision"], "CONTINUE")
        self.assertEqual(self.j.see("file.opens=yes")["decision"], "COMPLETE")

    def test_change(self):
        self.j.see("app.ready=yes")
        self.j.see("file.opens=yes")
        self.j.add("change", target="app")
        self.j.see("app.ready=yes", error="wrong_version")
        self.assertEqual(self.j.see("app.ready=yes", 2)["next"]["check"], "file.opens=yes")

    def test_wrong_property(self):
        self.assertEqual(self.j.see("launcher.ready=yes")["accepted"], 0)

    def test_pause(self):
        self.j.add("pause")
        self.j.see("app.ready=yes", error="paused")
        self.assertEqual(self.j.call()["decision"], "PAUSED")
        self.assertEqual(self.j.add("resume")["decision"], "CONTINUE")

    def test_partial(self):
        self.j.see("pool.free=no")
        self.j.add("block", outcome="export", evidence="pool.free=no")
        self.assertEqual(self.j.call()["decision"], "BLOCKED")
        self.assertEqual(self.j.see("pool.free=yes")["decision"], "CONTINUE")

    def test_unsupported_block(self):
        self.j.add("block", outcome="export", evidence="pool.free=no", error="invalid_transition")

    def test_scope(self):
        state = self.j.add("supersede", outcome="export", reason="user withdrew export")
        self.assertEqual((state["requested"], state["accepted"], state["decision"]), (1, 0, "COMPLETE"))

    def test_reconcile(self):
        state = self.j.add("job", handle="existing", outcome="export")
        self.assertEqual(state["next"]["reconcile"], "existing")
        self.j.add("job", handle="second", outcome="export", error="invalid_transition")
        self.assertEqual(self.j.add("finish", handle="existing")["accepted"], 0)

    def recommend(self):
        return self.j.add("recommend", id="fix", outcome="export", action="repair export", proof="file.opens=yes")

    def test_advice_proof_must_follow_action(self):
        self.j.see("app.ready=yes")
        self.j.see("file.opens=yes")
        self.assertEqual(self.recommend()["decision"], "CONTINUE")
        self.assertEqual(self.j.add("act", id="fix")["advice"]["fix"]["status"], "pending")
        self.assertEqual(self.j.see("file.opens=yes")["decision"], "COMPLETE")

    def test_contrary_evidence(self):
        self.recommend()
        self.j.add("reject", id="fix", contrary="policy.allows=no", error="invalid_transition")
        self.j.see("policy.allows=no")
        state = self.j.add("reject", id="fix", contrary="policy.allows=no")
        self.assertEqual(state["accepted"], 0)
        self.assertEqual(state["advice"]["fix"]["status"], "justified rejection")
        state = self.j.add("change", target="policy")
        self.assertEqual(state["advice"]["fix"]["status"], "pending")

    def test_usage(self):
        self.recommend()
        event = dict(receipt="r1", advice="fix", elapsed_ms=50, input_tokens=21, output_tokens=10)
        state = self.j.add("usage", **event)
        self.assertIsNone(state["usage"]["r1"]["confirmed_usd"])
        self.assertEqual(state["totals"], dict(receipts=1, elapsed_ms=50, tokens=31, confirmed_usd=None))
        self.assertEqual(state["usage"]["r1"]["advice"], "fix")
        self.j.add("usage", **event, error="invalid_transition")
        totals = self.j.add("usage", receipt="r2", elapsed_ms=10, confirmed_usd=1)["totals"]
        self.assertEqual(totals, dict(receipts=2, elapsed_ms=60, tokens=None, confirmed_usd=None))

    def test_rejection_and_block_cannot_revive(self):
        self.recommend()
        fact = "policy.allows=no"
        self.j.see(fact)
        self.j.add("reject", id="fix", contrary=fact)
        self.j.add("block", outcome="export", evidence=fact)
        self.j.add("change", target="other")
        self.assertEqual(self.j.see(fact)["decision"], "BLOCKED")
        self.j.add("change", target="policy")
        state = self.j.see(fact, 2)
        self.assertEqual(state["decision"], "CONTINUE")
        self.assertEqual(state["advice"]["fix"]["status"], "pending")
        self.j.add("reject", id="fix", contrary=fact)
        self.j.add("block", outcome="export", evidence=fact)
        self.j.see("policy.allows=yes", 2)
        state = self.j.see(fact, 2)
        self.assertEqual(state["decision"], "CONTINUE")
        self.assertEqual(state["advice"]["fix"]["status"], "pending")

    def test_duplicate(self):
        self.j.see("app.ready=yes")
        original = self.j.path.read_bytes()
        self.j.call(json.loads(original.splitlines()[-1]))
        self.assertEqual(original, self.j.path.read_bytes())

    def test_conflict(self):
        self.j.call(dict(seq=1, event=dict(kind="pause")), "sequence_conflict")

    def test_missing_sequence(self):
        self.j.call(dict(seq=3, event=dict(kind="pause")), "sequence_conflict")

    def test_duplicate_goal(self):
        j = Journal(self.j.path.with_name("new"))
        goal = dict(id="a", checks=["app.ready=yes"])
        j.add("start", objective="demo", outcomes=[goal, goal], error="invalid_outcomes")

    def test_no_claim_override(self):
        self.j.add("claim", outcome="export", error="invalid_event")

    def test_private_fields(self):
        self.j.add("usage", receipt="id", elapsed_ms=1, conversation="private", error="invalid_event")
        self.assertNotIn(b"private", self.j.path.read_bytes())

    def test_torn_record(self):
        with self.j.path.open("ab") as f:
            f.write(b'{"seq":2')
        self.j.call(error="incomplete_tail")
        self.j.add("pause", error="incomplete_tail")

    def test_corrupt_record(self):
        with self.j.path.open("ab") as f:
            f.write(b'{}\n')
        self.j.call(error="corrupt_record")

    def test_journal_sequence(self):
        line = self.j.path.read_bytes()
        self.j.path.write_bytes(line + line)
        self.j.call(error="sequence_gap")

    def test_frozen_cases(self):
        cases, runs = (score.read(FROZEN / name) for name in ("cases.jsonl", "runs.jsonl"))
        for key, case in cases.items():
            with self.subTest(case=key):
                j = Journal(self.j.path.with_name(key))
                j.start(case["outcomes"], case["draft"])
                for fact in case["initial"]:
                    j.see(fact)
                replay = score.score(case, runs[key])
                for phase in score.PHASES:
                    if phase == "response":
                        for name, (goal, proof, *_) in case.get("advice", {}).items():
                            j.add("recommend", id=name, outcome=goal, action=name, proof=proof)
                    for directive in case.get("directives", {}).get(phase, []):
                        if directive == "pause":
                            j.add("pause")
                        else:
                            j.add("change", target=directive.split()[1])
                    for raw in runs[key][phase]:
                        match raw.split():
                            case ["see", fact, version]:
                                current = j.call()["versions"].get(fact.split(".")[0], 1)
                                j.see(fact, int(version), "wrong_version" if int(version) != current else None)
                                for goal, proof in case.get("block", {}).items():
                                    if fact == proof:
                                        j.add("block", outcome=goal, evidence=fact)
                            case ["act", name] if name in case.get("advice", {}):
                                j.add("act", id=name)
                            case ["reject", name]:
                                j.add("reject", id=name, contrary=case["advice"][name][2])
                            # Reports and non-advice actions are never proof.
                    state = j.call()
                    expected = replay["checkpoints"][phase]
                    self.assertEqual(state["accepted"], list(expected["status"].values()).count("verified"))
                    for name, status in expected["status"].items():
                        self.assertEqual(state["outcomes"][name]["status"],
                                         "pending" if status == "unsupported" else status)
                    for name, status in expected["advice"].items():
                        self.assertEqual(state["advice"][name]["status"], status)


if __name__ == "__main__":
    unittest.main()
