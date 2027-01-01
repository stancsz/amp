"""Offline integration checks for task-bound AMP checkpoints."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "amp" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import auto_amp
import checkpoints
import consult
import delivery_gate
import workspace


class CheckpointIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.project = self.root / "project"
        self.project.mkdir()
        self.observation = self.root / "observation.txt"
        self.observation.write_text("Observed export test result")
        _, self.scratch = workspace.scaffold(self.project, "task", self.root / "notes")

    def event(self, kind="recovery", **changes):
        return dict(dict(id=kind, kind=kind, problem="Repair export", choice="Check export", question="Which check?",
                         material=False, delegated=False, failures=0, minutes=0, related=False,
                         negligible=False, sol_failed=False, consequential=False, attempt="attempt-1",
                         evidence={str(self.observation): self.ref(self.observation)["sha256"]},
                         reason="No material decision remains"), **changes)

    def ref(self, path):
        return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    def report(self):
        return {"scratch": str(self.scratch), "task_id": "task", "required": ["export"],
                "outcomes": {"export": {"state": "verified", "current": True, "evidence": "Reopened"}}}

    def test_new_and_resume_preserve_history(self):
        ledger = checkpoints.ledger_path(self.scratch)
        checkpoints.record(self.scratch, "task", self.event())
        before = ledger.read_bytes()
        workspace.scaffold(self.project, "task", self.root / "notes")
        self.assertEqual(before, ledger.read_bytes())
        self.assertEqual(workspace.remaining(self.scratch), 2)  # Empty outcome list still needs repair.
        ledger.unlink()
        self.assertEqual(workspace.remaining(self.scratch), 2)
        with self.assertRaises((ValueError, OSError)):
            consult.checkpoint_decision(self.scratch, self.event(), tier="routine")

    def test_remaining_requires_all_checkpoints_before_complete(self):
        self.scratch.write_text(self.scratch.read_text(encoding="utf-8").replace(
            "## Outcomes\n", "## Outcomes\n- [x] Export | verified\n"), encoding="utf-8")
        self.assertEqual(workspace.remaining(self.scratch), 2)
        self.scratch.write_text(self.scratch.read_text(encoding="utf-8").replace(
            "- [x] Export | verified", "- [ ] Export"), encoding="utf-8")
        self.assertEqual(workspace.remaining(self.scratch), 1)
        self.scratch.write_text(self.scratch.read_text(encoding="utf-8").replace(
            "- [ ] Export", "- [x] Export | verified"), encoding="utf-8")
        for kind in checkpoints.KINDS:
            checkpoints.record(self.scratch, "task", self.event(kind))
        self.assertEqual(workspace.remaining(self.scratch), 0)

    def test_gate_requires_five_decisions_and_rejects_stale_evidence(self):
        with self.assertRaises(ValueError):
            delivery_gate.decide(self.report())
        for kind in checkpoints.KINDS:
            checkpoints.record(self.scratch, "task", self.event(kind))
        self.assertEqual(delivery_gate.decide(self.report())[0], "COMPLETE")
        self.assertEqual(delivery_gate.decide({"stop": True, "scratch": "missing"})[0], "STOP")
        self.assertEqual(delivery_gate.decide({"required": ["export"], "outcomes":
                         {"export": {"state": "verified", "current": True, "evidence": "Reopened"}}})[0], "COMPLETE")
        checkpoints.ledger_path(self.scratch).unlink()
        with self.assertRaises((ValueError, OSError)):
            delivery_gate.decide(self.report())

    def test_exhausted_shared_task_on_resume_and_worker(self):
        for n in range(1, 21):
            marker = self.scratch.with_name(f"consultation.{n:02}.once")
            self.assertEqual(auto_amp.next_slot(marker.parent, 20), n)
            marker.write_text(str(n))
            marker.with_name(marker.stem + "-log.jsonl").write_text(json.dumps(dict(
                receipt_id=str(n), dispatch_count=1, synthetic=False, outcome="completed",
                served_model="model", profile={"model": "model"}, provider="codex")))
        for actor in ("resume", "worker"):
            with self.subTest(actor=actor):
                self.assertIsNone(auto_amp.next_slot(self.scratch.parent, 21))
                with self.assertRaisesRegex(ValueError, "allowance"):
                    consult.consult(b"{}", self.scratch.with_name("consultation.21.once"), [], None,
                                    run=lambda *_: self.fail("dispatch"), checkpoint=self.event())
                self.assertEqual(checkpoints.evaluate(self.event())["status"], "NOT_APPLICABLE")

    def test_advice_scope(self):
        for text in ("not json", "{}", json.dumps(dict(problem="other", action="Check export",
                         invariant="export", probe="run", expected="passed"))):
            with self.assertRaises(ValueError):
                checkpoints.guidance(text, self.event())

    def test_tier_and_signal_are_bound(self):
        routine = self.event(failures=2)
        self.assertEqual(consult.checkpoint_decision(self.scratch, routine)["tier"], "routine")
        with self.assertRaises(ValueError):
            consult.checkpoint_decision(self.scratch, routine, tier="strong")
        strong = self.event(failures=3, consequential=True)
        self.assertEqual(consult.checkpoint_decision(self.scratch, strong)["tier"], "strong")
        path = self.scratch.with_name("auto-decision.json")
        path.write_text(json.dumps({"reason": "repeat", "event": strong}))
        self.assertEqual(auto_amp.checkpoint_signal(self.scratch, "repeat"), (strong, "strong"))
        with self.assertRaises(ValueError):
            auto_amp.checkpoint_signal(self.scratch, "weak")
        path.write_text(json.dumps({"reason": "repeat", "event": self.event()}))
        with self.assertRaises(ValueError):
            auto_amp.checkpoint_signal(self.scratch, "repeat")

    def test_hook_holds_unprepared_and_routes_matching_signal(self):
        home = self.root / "profile"
        sessions = home / "sessions"
        sessions.mkdir(parents=True)
        transcript = sessions / "rollout-session.jsonl"
        transcript.write_text(
            json.dumps({"type": "response_item", "payload": {"type": "custom_tool_call",
                       "input": "python 'scripts/workspace.py' task"}}) + "\n" +
            json.dumps({"type": "response_item", "payload": {"type": "message", "role": "assistant",
                       "phase": "commentary", "content": [{"text":
                       "The adjustment made no visible difference."}]}}) + "\n", encoding="utf-8")
        _, scratch = workspace.scaffold(self.project, "task", workspace.notes_base(self.project))
        event = dict(hook_event_name="PostToolUse", cwd=str(self.project), transcript_path=str(transcript),
                     session_id="session", tool_name="Bash", tool_input={"command": "test"},
                     tool_response={"exit_code": 0}, tool_use_id="one")
        calls = []
        def ask(packet, marker, attachments, journal):
            calls.append(json.loads(packet))
            return {"state": "advice-pending-verification", "advice": "Check control", "receipt_file": "fixture"}
        self.assertIn("No dispatch", auto_amp.handle(event, self.project, home, ask))
        self.assertFalse(calls)
        scratch.with_name("auto-decision.json").write_text(
            json.dumps({"reason": "weak", "event": self.event(failures=2)}), encoding="utf-8")
        self.assertIn("consulted", auto_amp.handle(dict(event, tool_use_id="two"), self.project, home, ask))
        self.assertEqual(len(calls), 1)
        self.assertIn("Checkpoint question: Which check?", calls[0]["evidence"])

    def test_prior_failure_history_prevents_tier_downgrade(self):
        checkpoints.record(self.scratch, "task", self.event(failures=3, consequential=True))
        new = self.event(failures=2)
        self.assertEqual(consult.checkpoint_decision(self.scratch, new)["tier"], "strong")
        with self.assertRaises(ValueError):
            consult.checkpoint_decision(self.scratch, new, tier="routine")
        marker = self.scratch.with_name("consultation.01.once")
        packet = json.dumps({"schema_version": 1, "operation": "ask", "payload": {},
                   "goal": "Objective: Repair export\nProposed approach: Check export\nUnresolved question: Which check?",
                   "evidence": ["Two attempts failed"], "constraints": ["No patch"]}).encode()
        def unexpected(*args, **kwargs):
            self.fail("Provider was invoked for an unauthorized tier")
        with self.assertRaises(ValueError):
            consult.consult(packet, marker, [], None, run=unexpected, checkpoint=new)

    def test_mocked_consult_receipt_verification_and_delivery(self):
        self.exercise_mocked_consult("codex", "gpt-6.2-sol", "gpt-6.2-sol")

    def test_openai_api_dated_model_receipt(self):
        self.exercise_mocked_consult("openai-api", "gpt-6-luna", "gpt-6-luna-2026-05-18")

    def test_openai_api_sol_model_receipt(self):
        self.exercise_mocked_consult("openai-api", "gpt-6.2-sol", "gpt-6.2-sol-2026-12-28")

    def test_native_model_matching_rejects_cross_model_and_invalid_suffix(self):
        for requested, other in (("gpt-6.2-sol", "gpt-6-luna"), ("gpt-6-luna", "gpt-6.2-sol")):
            self.assertTrue(consult.served_matches(requested, requested, "openai-api"))
            self.assertTrue(consult.served_matches(requested + "-2026-12-28", requested, "openai-api"))
            self.assertFalse(consult.served_matches(other + "-2026-12-28", requested, "openai-api"))
            self.assertFalse(consult.served_matches(requested + "-123", requested, "openai-api"))
            self.assertFalse(consult.served_matches(requested + "-2026-12-28", requested, "codex"))

    def test_openai_api_strong_model_receipt(self):
        self.exercise_mocked_consult("openai-api", "gpt-6.3-astra", "gpt-6.3-astra", tier="strong")

    def exercise_mocked_consult(self, provider, model, served, tier="routine"):
        event = self.event(failures=3, consequential=True) if tier == "strong" else self.event(failures=2)
        marker = self.scratch.with_name("consultation.01.once")
        packet = json.dumps({"schema_version": 1, "operation": "ask", "payload": {},
                 "goal": "Objective: Repair export\nProposed approach: Check export\nUnresolved question: Which check?",
                 "evidence": ["Two attempts failed"], "constraints": ["No patch"]}).encode()
        receipt = {"receipt_id": "receipt-1", "operation": "ask", "outcome": "completed",
                   "provider": provider, "synthetic": False, "dispatch_count": 1,
                   "served_model": served, "profile": {"model": model, "effort": "medium"}}
        advice = json.dumps(dict(problem=event["problem"], action=event["choice"], invariant="preserve export",
                                 probe="test boundary", expected="Boundary test passed"))
        def run(args, data=None):
            if args[0] == "config":
                body = {"provider": provider, "model": model, "effort": "medium", "provider_enabled": True}
            elif args[0] == "validate":
                body = {"valid": True, "model": model, "operation": "ask", "review_sha256": "a"*64}
            else:
                self.assertEqual(args[0], "run")
                marker.write_text("receipt-1")
                Path(args[args.index("--receipt-file") + 1]).write_text(json.dumps(receipt))
                body = {"schema_version": 1, "status": "completed", "operation": "ask",
                        "receipt_id": "receipt-1", "receipt_write_failed": False, "receipt": receipt,
                        "contribution": {"type": "insight", "text": advice if tier == "strong" else "Check the boundary"}}
            return subprocess.CompletedProcess(args, 0, json.dumps(body).encode())
        if tier == "strong":
            with self.assertRaisesRegex(ValueError, "choice must be bound"):
                consult.consult(packet, marker, [], None, run=run, checkpoint=dict(event, choice="Unreviewed"), tier=tier)
            self.assertFalse(marker.exists())
        result = consult.consult(packet, marker, [], None, run=run, checkpoint=event, tier=tier)
        self.assertEqual(result["state"], "advice-pending-verification")
        response = self.scratch.parent / result["response_file"]
        observation = "Boundary test passed"
        with self.assertRaises(ValueError):
            consult.verify_checkpoint_response(self.scratch, dict(event, problem="Unrelated"), response, observation)
        if tier == "strong":
            self.assertEqual(json.loads(result["advice"])["probe"], "test boundary")
            with self.assertRaisesRegex(ValueError, "Reassess"):
                consult.verify_checkpoint_response(self.scratch, event, response, "failed")
            self.assertFalse(response.with_suffix(".advice.json").exists())
        verified = consult.verify_checkpoint_response(self.scratch, event, response, observation)
        self.assertEqual(verified["status"], "CONSULTED")
        self.assertEqual(checkpoints.record(self.scratch, "task", event), verified)
        self.assertEqual(checkpoints.evaluate_task(self.scratch, "task",
                         dict(event, choice="Change export"))["status"], "CONSULT_REQUIRED")
        changed = self.root / "new-observation"
        changed.write_text("Contrary result")
        fresh = dict(event, evidence={str(changed): self.ref(changed)["sha256"]})
        self.assertEqual(checkpoints.evaluate_task(self.scratch, "task", fresh)["status"], "CONSULT_REQUIRED")
        proof = response.with_suffix(".advice.json")
        for kind in checkpoints.KINDS:
            if kind != "recovery":
                checkpoints.record(self.scratch, "task", self.event(kind))
        self.assertEqual(delivery_gate.decide(self.report())[0], "COMPLETE")
        proof.write_text("{}")
        with self.assertRaises(ValueError):
            delivery_gate.decide(self.report())


if __name__ == "__main__":
    unittest.main()
