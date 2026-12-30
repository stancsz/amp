"""Automatic hook replay with intercepted provider and isolated task storage."""
import json
import hashlib
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/amp/scripts"))
import auto_amp as hook
import install_hook


class Automatic(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root/"nested").mkdir()
        self.home = self.root/"profile"/".codex"
        self.path = self.home/"sessions/rollout-replay.jsonl"
        self.path.parent.mkdir(parents=True)
        self.path.touch()
        self.event = dict(hook_event_name="PostToolUse", cwd=str(self.root),
                          transcript_path=str(self.path), session_id="replay",
                          tool_name="Bash", tool_input={"command":"private-canary"},
                          tool_response={"exit_code":0})
        self.sent = []
        # These replay tests exercise legacy routing. New checkpoint behavior
        # has separate integration tests with the real scaffold.
        original_scaffold = hook.workspace.scaffold
        def legacy_scaffold(*args, **kwargs):
            memory, scratch = original_scaffold(*args, **kwargs)
            import checkpoints
            ledger = checkpoints.ledger_path(scratch)
            if ledger.exists():
                ledger.unlink()
            scratch.write_text(scratch.read_text(encoding="utf-8").replace(
                checkpoints.marker(scratch.parent.name), ""), encoding="utf-8")
            return memory, scratch
        scaffold_patch = patch.object(hook.workspace, "scaffold", side_effect=legacy_scaffold)
        scaffold_patch.start()
        self.addCleanup(scaffold_patch.stop)

    def ask(self, packet, marker, attachments, journal):
        self.assertNotIn(b"private-canary", packet)
        self.assertFalse(attachments)
        self.sent.append(json.loads(packet))
        return dict(state="advice-pending-verification", advice="Test the control", receipt_file="fixture")

    def call(self, i=1, t=0):
        return hook.handle(dict(self.event, tool_use_id=str(i)), self.root, self.home, self.ask, lambda:t)

    def exact_call(self, t=0):
        return hook.handle(dict(self.event), self.root, self.home, self.ask, lambda:t)

    def test_observer_uses_bounded_python_file_buffer(self):
        original = Path.open
        seen = []

        def record_open(path, mode="r", buffering=-1, encoding=None, errors=None, newline=None):
            if path == self.path and mode == "rb":
                seen.append(buffering)
            return original(path, mode, buffering, encoding, errors, newline)

        with patch.object(Path, "open", record_open):
            hook.observe(self.path)
        self.assertEqual(seen, [1024 * 1024])

    def test_observe_only_exact_scope_records_classification_without_side_effects(self):
        scratch = self.bind()
        self.say("The measured output changed, but the observed outcome remains below acceptance; neither candidate passed.")
        self.event.update(turn_id="turn-observe", tool_use_id="tool-observe", tool_response="private-canary")
        self.write_parent_completion(self.event, 1, "failed")
        before = scratch.read_bytes()
        trial = self.observe_scope()
        reservation = trial/"reservation-0.json"
        reservation.write_bytes(b"existing reservation bytes")
        event = dict(self.event)
        self.assertTrue(hook.observe_only_scope(trial, event, lambda:1000))
        with patch.object(hook, "observe", wraps=hook.observe) as observe:
            result = hook.handle(event, self.root, self.home, self.ask, lambda:1000,
                                 trial=trial, observe_only=True)
        self.assertIsNone(result)
        self.assertEqual(observe.call_count, 1)
        self.assertFalse(self.sent)
        self.assertEqual(scratch.read_bytes(), before)
        self.assertEqual(reservation.read_bytes(), b"existing reservation bytes")
        self.assertFalse(list(scratch.parent.glob("auto-amp.json")))
        records = [json.loads(line) for line in (trial/"events.jsonl").read_text().splitlines()]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["outcome"], "observe-only-classified")
        self.assertEqual(records[0]["reason"], "weak")
        self.assertIs(records[0]["failed"], True)
        self.assertNotIn("private-canary", (trial/"events.jsonl").read_text())

    def test_observe_only_scope_is_exact_and_expiring(self):
        trial = self.observe_scope(expires_at=1500)
        self.assertTrue(hook.observe_only_scope(trial, self.event, lambda:1000))
        self.assertFalse(hook.observe_only_scope(trial, dict(self.event, session_id="other"), lambda:1000))
        self.assertFalse(hook.observe_only_scope(trial, dict(self.event, cwd=str(self.root/"other")), lambda:1000))
        self.assertFalse(hook.observe_only_scope(trial, self.event, lambda:1500))
        self.assertFalse(hook.observe_only_scope(trial, self.event, lambda:599))
        self.assertTrue(hook.observe_only_scope(trial, self.event, lambda:600))
        self.assertFalse(hook.observe_only_scope(trial, dict(self.event, cwd=None), lambda:1000))
        self.assertFalse(hook.observe_only_scope(trial, self.event, lambda:599))
        self.assertFalse(hook.observe_only_scope(trial, dict(self.event, cwd=None), lambda:1000))
        scope_path = trial/"scope.json"
        scope = json.loads(scope_path.read_text())
        scope.pop("observe_only")
        scope_path.write_text(json.dumps(scope))
        self.assertFalse(hook.observe_only_scope(trial, self.event, lambda:1000))

    def test_observe_only_invalid_scope_returns_without_falling_through(self):
        trial = self.observe_scope(expires_at=999)
        with patch.object(hook, "observe", wraps=hook.observe) as observe:
            result = hook.handle(dict(self.event, tool_response={"exit_code":1}), self.root,
                                 self.home, self.ask, lambda:1000, trial=trial)
        self.assertIsNone(result)
        self.assertEqual(observe.call_count, 0)
        self.assertFalse(self.sent)
        self.assertFalse((trial/"events.jsonl").exists())

    def test_observe_only_trace_distinguishes_unknown_failure_and_success(self):
        scratch = self.bind()
        self.say("The bind-pose capture is clean, while the Range-driven capture is distorted; the measured outcome shows no meaningful improvement.")
        trial = self.observe_scope()
        original = scratch.read_bytes()
        cases = [("failure", 1, "failed", "opaque"),
                 ("success", 0, "completed", "opaque"),
                 ("unknown", None, None, "Process exited with code 1")]
        for tool, code, status, response in cases:
            self.event.update(turn_id="turn-"+tool, tool_use_id=tool, tool_response=response)
            if status:
                self.write_parent_completion(self.event, code, status)
            self.assertIsNone(hook.handle(dict(self.event), self.root, self.home, self.ask, lambda:1000,
                                          trial=trial, observe_only=True))
        records = [json.loads(line) for line in (trial/"events.jsonl").read_text().splitlines()]
        self.assertEqual([record["outcome"] for record in records],
                         ["observe-only-classified"] * 3)
        self.assertEqual([record["failed"] for record in records], [True, False, None])
        self.assertEqual(scratch.read_bytes(), original)
        self.assertFalse(self.sent)
        self.assertFalse(list(scratch.parent.glob("auto-amp.json")))
        self.assertNotIn("Process exited with code 1", (trial/"events.jsonl").read_text())

    def test_observe_only_entrypoint_emits_classification_without_dispatch(self):
        self.bind()
        self.say("The bind-pose capture is clean, while the Range-driven capture is distorted; the revised output shows no meaningful improvement.")
        self.event.update(turn_id="turn-main", tool_use_id="tool-main", tool_response="private-canary")
        self.write_parent_completion(self.event, 1, "failed")
        trial = self.observe_scope(expires_at=time.time()+60)
        reservation = trial/"reservation-0.json"
        reservation.write_bytes(b"keep")
        env = dict(os.environ, CODEX_HOME=str(self.home), HOME=str(self.root/"no-amp-home"),
                   USERPROFILE=str(self.root/"no-amp-home"))
        result = subprocess.run([sys.executable, str(Path(hook.__file__).resolve()), "--observe-only",
                                 "--project-root", str(self.root)],
                                input=json.dumps(self.event), text=True, capture_output=True,
                                cwd=self.root, env=env, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {})
        self.assertEqual(reservation.read_bytes(), b"keep")
        records = [json.loads(line) for line in (trial/"events.jsonl").read_text().splitlines()]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["outcome"], "observe-only-classified")
        self.assertEqual(records[0]["reason"], "weak")
        self.assertIs(records[0]["failed"], True)
        self.assertNotIn("private-canary", (trial/"events.jsonl").read_text())

    def test_explicit_observe_only_cli_fails_closed_for_invalid_scopes(self):
        trial = self.observe_scope(expires_at=time.time()+600)
        reservation = trial/"reservation-0.json"
        reservation.write_bytes(b"keep")
        env = dict(os.environ, CODEX_HOME=str(self.home), HOME=str(self.root/"no-amp-home"),
                   USERPROFILE=str(self.root/"no-amp-home"))
        script = str(Path(hook.__file__).resolve())
        cases = [None,
                 dict(sessions={"replay":str(self.root)}, additional_cwds={},
                      until=time.time()-1, observe_only=True),
                 dict(sessions={"replay":str(self.root/"other")}, additional_cwds={},
                      until=time.time()+600, observe_only=True),
                 dict(sessions={"replay":str(self.root)}, additional_cwds={},
                      until=time.time()+3600, observe_only=True)]
        for scope in cases:
            with self.subTest(scope=scope):
                scope_path=trial/"scope.json"
                if scope is None:
                    scope_path.unlink(missing_ok=True)
                else:
                    scope_path.write_text(json.dumps(scope))
                result=subprocess.run([sys.executable, script, "--observe-only", "--project-root", str(self.root)],
                                      input=json.dumps(self.event), text=True, capture_output=True,
                                      cwd=self.root, env=env, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), {})
                self.assertFalse((trial/"events.jsonl").exists())
                self.assertEqual(reservation.read_bytes(), b"keep")
                self.assertFalse(list((hook.workspace.notes_base(self.root)).rglob("auto-amp.json")))

    def test_expired_implicit_observe_scope_preserves_default_quiet_path(self):
        scratch=self.bind()
        trial=self.observe_scope(expires_at=time.time()-1)
        self.event.update(tool_use_id="expired-implicit", tool_input={"command":"fresh-failure"},
                          tool_response={"exit_code":1})
        env=dict(os.environ, CODEX_HOME=str(self.home), HOME=str(self.root/"no-amp-home"),
                 USERPROFILE=str(self.root/"no-amp-home"))
        result=subprocess.run([sys.executable, str(Path(hook.__file__).resolve()), "--project-root", str(self.root)],
                              input=json.dumps(self.event), text=True, capture_output=True,
                              cwd=self.root, env=env, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {})
        state=hook.workspace.paths(self.root, "reload", hook.workspace.notes_base(self.root))[1].parent/"auto-amp.json"
        self.assertTrue(state.is_file())
        self.assertFalse((trial/"events.jsonl").exists())
        self.assertFalse(self.sent)
        (trial/"scope.json").write_text(json.dumps(dict(
            sessions={"different-session":str(self.root)}, additional_cwds={},
            until=time.time()+600, observe_only=True)))
        self.event.update(tool_use_id="unrelated-session", tool_input={"command":"another-failure"})
        result=subprocess.run([sys.executable, str(Path(hook.__file__).resolve()), "--project-root", str(self.root)],
                              input=json.dumps(self.event), text=True, capture_output=True,
                              cwd=self.root, env=env, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {})
        self.assertTrue(state.is_file())
        self.assertFalse((trial/"events.jsonl").exists())

    def test_agent_id_guard_excludes_subagent_events_before_observation(self):
        # Same sanitized PostToolUse fixture; only agent_id differs. The parent
        # reaches transcript observation, while the subagent must return first.
        with patch.object(hook, "observe", wraps=hook.observe) as observe:
            parent = hook.handle(dict(self.event, tool_use_id="parent"), self.root,
                                 self.home, self.ask)
            self.assertIsNone(parent)
            self.assertEqual(observe.call_count, 1)
            self.assertFalse(self.sent)  # no actual or intercepted dispatch

            child = hook.handle(dict(self.event, tool_use_id="child", agent_id="child-123"),
                                self.root, self.home, self.ask)
            self.assertIsNone(child)
            self.assertEqual(observe.call_count, 1)
            self.assertFalse(self.sent)

    def append(self, **payload):
        with self.path.open("a", encoding="utf8") as f:
            f.write(json.dumps(dict(type="response_item", payload=payload))+"\n")

    def say(self, text, role="assistant"):
        self.append(type="message", role=role, phase="commentary", content=[dict(text=text)])

    def bind(self):
        self.append(type="custom_tool_call", input="python 'scripts/workspace.py' reload")
        return hook.workspace.scaffold(self.root,"reload",hook.workspace.notes_base(self.root))[1]

    def pqg_manifest(self, scratch, *, required=True, with_direct=True):
        artifact = self.root / "product.png"
        from struct import pack
        import zlib
        def chunk(kind, payload):
            return pack(">I", len(payload)) + kind + payload + pack(">I", zlib.crc32(kind+payload))
        artifact.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", pack(">IIBBBBB",1,1,8,2,0,0,0))
                             + chunk(b"IDAT", zlib.compress(b"\x00abc")) + chunk(b"IEND",b""))
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        evidence = {"scope":"project", "path":"product.png", "sha256":digest}
        value = dict(version=1, criterion=dict(id="visual", target="matched view",
                     modality="visual", required=required), artifact=evidence,
                     options=["local material check", "matched render"])
        if with_direct:
            value["direct"] = dict(artifact_sha256=digest, evidence=evidence,
                                   modality="visual", result="below_target")
        else:
            proof = self.root/"technical.json"
            proof.write_bytes(b"test passed")
            value["technical"] = dict(artifact_sha256=digest,
                                      evidence={"scope":"project", "path":"technical.json",
                                                "sha256":hashlib.sha256(proof.read_bytes()).hexdigest()},
                                      passed=True)
        manifest = scratch.parent/"product-quality.json"
        manifest.write_text(json.dumps(value))
        return manifest

    def test_pqg_hook_routes_review_once_without_dispatch(self):
        scratch = self.bind()
        self.pqg_manifest(scratch)
        result = self.call()
        self.assertIn("Product Quality Gate", result)
        self.assertIn("same consultation ledger/slot", result)
        self.assertNotIn("original-example-private", result)
        self.assertIsNone(self.call())
        self.assertIsNone(self.call(2))
        self.assertFalse(self.sent)
        self.assertFalse(list(scratch.parent.glob("consultation*.once")))

    def test_pqg_hook_coalesces_stall_and_deduplicates_later_hook(self):
        scratch = self.bind()
        self.pqg_manifest(scratch)
        self.say("The measured output changed, but the outcome remains below acceptance.")
        result = self.call()
        self.assertIn("Coalesce the existing weak signal", result)
        self.assertIsNone(self.call(2))
        self.assertFalse(self.sent)

    def test_pqg_local_only_does_not_consume_real_stall(self):
        scratch = self.bind()
        self.pqg_manifest(scratch, with_direct=False)
        self.say("The measured output changed, but the outcome remains below acceptance.")
        result = self.call()
        self.assertIn("No model dispatch", result)
        self.assertFalse(self.sent)
        result = self.call(2)
        self.assertIn("consulted", result)
        self.assertEqual(len(self.sent), 1)

    def test_pqg_held_ready_signal_allows_stall_after_hold_removed(self):
        scratch = self.bind()
        self.pqg_manifest(scratch)
        original = scratch.read_text()
        scratch.write_text(original + "\nNO_DISPATCH\n")
        self.say("The measured output changed, but the outcome remains below acceptance.")
        result = self.call()
        self.assertIn("No automatic dispatch", result)
        self.assertFalse(self.sent)
        scratch.write_text(original)
        result = self.call(2)
        self.assertIn("Product Quality Gate", result)
        self.assertIn("same consultation ledger/slot",result)
        self.assertFalse(self.sent)
        self.assertIsNone(self.call(3,t=1))
        result=self.call(4,t=61)
        self.assertIn("consulted",result)
        self.assertEqual(len(self.sent),1)

    def test_review_sample_producer_to_hook_readiness_and_disposition(self):
        scratch = self.bind()
        manifest = self.pqg_manifest(scratch)
        manifest.unlink()
        script = Path(hook.__file__).with_name("review.py")
        result = subprocess.run([sys.executable,str(script),str(scratch.parent),"init",
                                 "--risk","visual","--brief","Matched bridge shot","--pick","compare",
                                 "--log",str(self.path)],cwd=self.root,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        result = subprocess.run([sys.executable,str(script),str(scratch.parent),"sample",
                                 "--files",str(self.root/"product.png")],cwd=self.root,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("PQG visual sample recorded", result.stdout)
        result = self.call()
        self.assertIn("Product Quality Gate",result)
        self.assertIn("No model dispatch",result)
        value = json.loads(manifest.read_text())
        value["options"] = ["local render comparison","integrate"]
        value["direct"]["result"] = "below_target"
        script = Path(hook.__file__).with_name("product_quality.py")
        args = [sys.executable,str(script),"record","--scratch",str(scratch),"--project-root",str(self.root)]
        result = subprocess.run(args,input=json.dumps(value),capture_output=True,text=True,cwd=self.root)
        self.assertEqual(result.returncode,0,result.stderr)
        result = self.call(2)
        self.assertIn("same consultation ledger/slot",result)
        self.assertIsNone(self.call(3))
        statefile = scratch.parent/"auto-amp.json"
        state = json.loads(statefile.read_text())
        cid, group = next((k,g) for k,g in state["pqg_candidates"].items() if g["phase"]=="product-ready")
        feedback = dict(candidate=cid,artifact_sha256=group["artifact"],
                        criterion_definition=group["definition"],question_material_sha256=group["question_material_sha256"],disposition="local-resolved",
                        action="Compare control",criterion="Inspect raw image",falsifier="Wrong road shape",
                        observation="No paid review requested")
        args[2]="dispose"
        result = subprocess.run(args,input=json.dumps(feedback),capture_output=True,text=True,cwd=self.root)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(json.loads(statefile.read_text())["pqg_candidates"][cid]["phase"],"disposed")
        self.assertFalse(self.sent)
        self.assertIsNone(self.call(4))

    def test_pqg_eligibility_transition_once_without_manifest_churn(self):
        scratch=self.bind()
        manifest=self.pqg_manifest(scratch)
        original=manifest.read_bytes()
        with patch.object(hook,"next_slot",return_value=None):
            self.assertIn("No automatic dispatch",self.call())
            self.assertIsNone(self.call(2))
        self.assertIn("same consultation ledger/slot",self.call(3))
        self.assertEqual(original,manifest.read_bytes())
        self.assertIsNone(self.call(4))
        self.assertFalse(self.sent)

    def test_pqg_bound_receipt_does_not_suppress_stall_indefinitely(self):
        scratch=self.bind()
        self.pqg_manifest(scratch)
        self.say("The measured output changed, but the outcome remains below acceptance.")
        self.assertIn("Coalesce",self.call(1,t=0))
        statefile=scratch.parent/"auto-amp.json"
        state=json.loads(statefile.read_text())
        cid=state["pqg_overlap"]["weak"]["candidate"]
        state["pqg_candidates"][cid]["consultation"]={"receipt_id":"test"}
        statefile.write_text(json.dumps(state))
        self.assertIsNone(self.call(2,t=30))
        self.assertIn("consulted",self.call(3,t=61))
        self.assertEqual(len(self.sent),1)

    def test_pqg_hook_material_question_change_reopens_once_after_bound_receipt(self):
        scratch=self.bind()
        manifest=self.pqg_manifest(scratch)
        self.assertIn("same consultation ledger/slot",self.call())
        statefile=scratch.parent/"auto-amp.json"
        old_id,old=next(iter(json.loads(statefile.read_text())["pqg_candidates"].items()))
        pqg=hook.product_quality
        packet=json.dumps(pqg.question(old_id,scratch,self.root)).encode()
        stage=pqg.stage_consultation(old_id,scratch,self.root,1,[str(self.root/"product.png")],"strong")
        profile=dict(provider="codex",schema_version=1,name="default-v1",revision=1,
                     model="gpt-6.3-astra",effort="medium",context=4096,answer=600,
                     edit_words=128,prompt_tokens=2000,timeout_ms=120000)
        review=dict(valid=True,operation="ask",model=profile["model"],review_sha256="1"*64,
                    attachments=[dict(kind="image",width=1,height=1)])
        pqg.prepare_consultation(old_id,scratch,self.root,1,packet,staged=stage,tier="strong",
                                 profile=profile,review=review)
        (scratch.parent/"consultation.01.once").write_text("old-receipt")
        (scratch.parent/"consultation.01-test.jsonl").write_text(json.dumps(dict(
            receipt_id="old-receipt",operation="ask",outcome="completed",synthetic=False,dispatch_count=1,
            provider="codex",served_model=profile["model"],profile={k:v for k,v in profile.items() if k!="provider"},
            attachments=review["attachments"])))
        pqg.bind_consultation(old_id,scratch,1,dict(state="advice-pending-verification",tier="strong",
                    provider="codex",model=profile["model"],effort="medium",review_sha256="1"*64))
        self.assertIsNone(self.call(2))
        value=json.loads(manifest.read_text())
        original_options=list(value["options"])
        value["options"]=["fresh local geometry check","alternate render procedure"]
        manifest.write_text(json.dumps(value))
        result=self.call(3)
        self.assertIn("review-question-changed",result)
        self.assertIn("same consultation ledger/slot",result)
        state=json.loads(statefile.read_text())
        new_id=state["pqg_candidates"][old_id]["superseded_by"]
        self.assertNotEqual(old_id,new_id)
        self.assertTrue(state["pqg_candidates"][new_id]["eligible"])
        self.assertEqual(hook.next_slot(scratch.parent,20),2)
        self.assertIsNone(self.call(4))
        self.assertEqual(len(list(scratch.parent.glob("consultation*.once"))),1)
        self.assertFalse(self.sent)
        value["options"]=original_options
        manifest.write_text(json.dumps(value))
        restored=self.call(5)
        self.assertIn("previous-review-restored",restored)
        self.assertIn("No additional dispatch",restored)
        self.assertNotIn("same consultation ledger/slot",restored)
        state=json.loads(statefile.read_text())
        self.assertEqual(len(state["pqg_candidates"]),2)
        self.assertEqual(state["pqg_candidates"][old_id]["phase"],"product-ready")
        self.assertFalse(state["pqg_candidates"][old_id]["eligible"])
        self.assertEqual(hook.next_slot(scratch.parent,20),2)
        self.assertIsNone(self.call(6))
        value["options"]=["fresh local geometry check","alternate render procedure"]
        manifest.write_text(json.dumps(value))
        self.call(7)
        value["options"]=original_options
        manifest.write_text(json.dumps(value))
        restored_again=self.call(8)
        self.assertIn("previous-review-restored",restored_again)
        self.assertIn("No additional dispatch",restored_again)
        self.assertIsNone(self.call(9))
        self.assertFalse(self.sent)

    def test_pqg_pending_changed_material_notice_can_resolve(self):
        import re
        scratch=self.bind()
        manifest=self.pqg_manifest(scratch,with_direct=False)
        pqg=hook.product_quality
        def identity(notice):
            match=re.search(r"Decision ([0-9a-f]{64}) \u00b7 artifact ([0-9a-f]{64}) \u00b7 criterion ([0-9a-f]{64}) \u00b7 question_material_sha256 ([0-9a-f]{64})",notice)
            self.assertIsNotNone(match,notice)
            cid,artifact,definition,material=match.groups()
            return dict(candidate=cid,artifact_sha256=artifact,criterion_definition=definition,
                        question_material_sha256=material,disposition="local-resolved",
                        action="inspect matched view",criterion="aligned",falsifier="gap",observation="local check")
        a=identity(self.call())
        self.assertIsNone(self.call(2))
        value=json.loads(manifest.read_text(encoding="utf8"))
        value["options"]=["new local route","alternative route"]
        manifest.write_text(json.dumps(value),encoding="utf8")
        with self.assertRaisesRegex(ValueError,"material"):
            pqg.dispose(a,scratch,self.root)
        b=identity(self.call(3))
        self.assertNotEqual(a["question_material_sha256"],b["question_material_sha256"])
        self.assertIsNone(self.call(4))
        with self.assertRaisesRegex(ValueError,"material"):
            pqg.dispose(a,scratch,self.root)
        self.assertEqual(pqg.dispose(b,scratch,self.root)["disposition"],"local-resolved")
        self.assertFalse(self.sent)

    def test_pqg_changed_material_notice_can_resolve_without_slot(self):
        import re
        scratch=self.bind()
        manifest=self.pqg_manifest(scratch)
        pqg=hook.product_quality
        def identity(notice):
            match=re.search(r"Decision ([0-9a-f]{64}) · artifact ([0-9a-f]{64}) · criterion ([0-9a-f]{64}) · question_material_sha256 ([0-9a-f]{64})",notice)
            self.assertIsNotNone(match,notice)
            cid,artifact,definition,material=match.groups()
            return dict(candidate=cid,artifact_sha256=artifact,criterion_definition=definition,
                        question_material_sha256=material,disposition="local-resolved",
                        action="inspect matched view",criterion="aligned",falsifier="gap",observation="local check")
        with patch.object(hook,"next_slot",return_value=None):
            a=identity(self.call())
            self.assertIsNone(self.call(2))
            value=json.loads(manifest.read_text())
            value["options"]=["new local route","alternative route"]
            manifest.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError,"material"):
                pqg.dispose(a,scratch,self.root)
            b=identity(self.call(3))
            self.assertNotEqual(a["question_material_sha256"],b["question_material_sha256"])
            self.assertIsNone(self.call(4))
            with self.assertRaisesRegex(ValueError,"material"):
                pqg.dispose(a,scratch,self.root)
            self.assertEqual(pqg.dispose(b,scratch,self.root)["disposition"],"local-resolved")
        self.assertFalse(self.sent)

    def test_pqg_local_closure_overlap_does_not_advertise_dispatch(self):
        scratch=self.bind()
        manifest=self.pqg_manifest(scratch)
        self.assertIn("same consultation ledger/slot",self.call())
        statefile=scratch.parent/"auto-amp.json"
        aid,group=next(iter(json.loads(statefile.read_text())["pqg_candidates"].items()))
        pqg=hook.product_quality
        disposition=dict(candidate=aid,artifact_sha256=group["artifact"],criterion_definition=group["definition"],
                         question_material_sha256=group["question_material_sha256"],disposition="local-resolved",action="inspect local mesh",criterion="visual geometry",
                         falsifier="gap remains",observation="direct sample")
        pqg.dispose(disposition,scratch,self.root)
        value=json.loads(manifest.read_text())
        ref=self.root/"plan.json"; ref.write_text("{}")
        import hashlib
        value["planned"]=dict(artifact_sha256=group["artifact"],operation="integration",estimated_seconds=100,
                              threshold_seconds=50,evidence=dict(scope="project",path=ref.name,sha256=hashlib.sha256(ref.read_bytes()).hexdigest()))
        manifest.write_text(json.dumps(value))
        notice=self.call(2)
        self.assertIn("prior-local-resolution",notice)
        self.assertNotIn("same consultation ledger/slot",notice)
        self.assertIn("no additional dispatch",notice)
        state=json.loads(statefile.read_text())
        bid,b=next((cid,g) for cid,g in state["pqg_candidates"].items() if cid!=aid)
        self.assertFalse(b["eligible"])
        with self.assertRaisesRegex(ValueError,"prior PQG local resolution"):
            pqg.stage_consultation(bid,scratch,self.root,1,[str(self.root/"product.png")],"strong")
        self.assertIsNone(self.call(3))
        value["options"]=["new local improvement","alternate prototype"]
        manifest.write_text(json.dumps(value))
        notice=self.call(4)
        self.assertIn("same consultation ledger/slot",notice)
        state=json.loads(statefile.read_text())
        self.assertTrue(state["pqg_candidates"][bid]["eligible"])
        self.assertTrue(pqg.stage_consultation(bid,scratch,self.root,1,[str(self.root/"product.png")],"strong"))
        self.assertFalse(self.sent)
        self.assertFalse((scratch.parent/"consultation.01.once").exists())

    def test_pqg_hook_unknown_or_spent_budget_only_local_review(self):
        scratch = self.bind()
        manifest = self.pqg_manifest(scratch)
        (scratch.parent/"consultation.01.once").write_text("unknown")
        result = self.call()
        self.assertIn("No automatic dispatch", result)
        self.assertNotIn("select the existing authorized strong-tier", result)
        self.assertFalse(self.sent)
        # A later distinct criterion, exhausted allowance even with valid
        # observations; mock the shared helper only, not the decision path.
        value = json.loads(manifest.read_text())
        value["criterion"]["id"] = "new-criterion"
        manifest.write_text(json.dumps(value))
        with patch.object(hook, "next_slot", return_value=None):
            result = self.call(2)
        self.assertIn("No automatic dispatch", result)
        self.assertFalse(self.sent)

    def test_pqg_hook_technical_pass_only_local_and_required_gate_preserved(self):
        scratch = self.bind()
        self.pqg_manifest(scratch, with_direct=False)
        result = self.call()
        self.assertIn("technical-pass-without-product-evidence", result)
        self.assertIn("Do not infer quality", result)
        self.assertFalse(self.sent)

    def test_pqg_hook_respects_paused_and_outside_scope(self):
        scratch = self.bind()
        self.pqg_manifest(scratch)
        scratch.write_text("PAUSED")
        self.assertIsNone(self.call())
        scratch.write_text("Proceed locally")
        event = dict(self.event, cwd=str(self.root/"nested"), tool_use_id="other")
        self.assertIsNone(hook.handle(event, self.root, self.home, self.ask))
        self.assertFalse(self.sent)

    def test_pqg_cli_detect_mode_uses_existing_post_tool_use_entrypoint(self):
        scratch = self.bind()
        self.pqg_manifest(scratch)
        event = dict(self.event, tool_use_id="pqg-cli")
        env = dict(os.environ, CODEX_HOME=str(self.home), HOME=str(self.root/"no-amp-home"),
                   USERPROFILE=str(self.root/"no-amp-home"))
        result = subprocess.run([sys.executable, str(Path(hook.__file__).resolve()),
                                 "--project-root", str(self.root)],
                                input=json.dumps(event), text=True, capture_output=True,
                                cwd=self.root, env=env, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("Product Quality Gate", output)
        self.assertIn("No automatic dispatch", output)
        self.assertFalse(list(scratch.parent.glob("consultation*.once")))

    def prefinish_scope(self, *, task="reload", expires_at=600, enabled=True,
                        allow_one_diagnostic=True, session_id=None, cwd=None):
        scope = dict(enabled=enabled, session_id=session_id or self.event["session_id"],
                     cwd=cwd or self.event["cwd"], task_id=task, expires_at=expires_at,
                     allow_one_diagnostic=allow_one_diagnostic)
        (self.home/"amp-prefinish-scope.json").write_text(json.dumps(scope))

    def observe_scope(self, *, session_id=None, cwd=None, expires_at=1500, enabled=True):
        folder = self.home/"amp-luna-trial"
        folder.mkdir(parents=True, exist_ok=True)
        key = session_id or self.event["session_id"]
        scope = dict(sessions={key:cwd or self.event["cwd"]},
                     additional_cwds={key:[str(self.root/"nested")]},
                     until=expires_at, observe_only=enabled)
        (folder/"scope.json").write_text(json.dumps(scope))
        return folder

    def child_scope(self, task="reload", agent_id="child-1", expires_at=1200,
                    ambiguity=False, recovery_status="authorized_available"):
        hook.workspace.scaffold(self.root, task, hook.workspace.notes_base(self.root))
        event = dict(self.event, agent_id=agent_id, tool_use_id="child-tool-1",
                     tool_response={"exit_code":1})
        scope = dict(enabled=True, parent_session_id=event["session_id"], agent_id=agent_id,
                     cwd=event["cwd"], task_id=task, expires_at=expires_at,
                     ambiguity=ambiguity, recovery_status=recovery_status)
        (self.home/"amp-child-scope.json").write_text(json.dumps(scope))
        return event

    def child_call(self, event, now=1000):
        return hook.handle(event, self.root, self.home, self.ask, lambda:now)

    def write_child_completion(self, event, code, status, *, thread_id=None, turn_id=None, tool_id=None,
                               path=None):
        path = path or self.home/"sessions"/f"rollout-{event['agent_id']}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        record = dict(type="event_msg", payload=dict(type="item_completed",
                       thread_id=thread_id or event["agent_id"], turn_id=turn_id or event["turn_id"],
                       item=dict(type="CommandExecution", id=tool_id or event["tool_use_id"],
                                 status=status, exit_code=code,
                                 command="do-not-read", aggregated_output="do-not-read")))
        with path.open("a", encoding="utf8") as stream:
            stream.write(json.dumps(record)+"\n")
        event["transcript_path"] = str(path)
        event["tool_response"] = ""
        return path

    def write_parent_completion(self, event, code, status, *, thread_id=None, turn_id=None, tool_id=None):
        record = dict(type="event_msg", payload=dict(type="item_completed",
                       thread_id=thread_id or event["session_id"], turn_id=turn_id or event["turn_id"],
                       item=dict(type="CommandExecution", id=tool_id or event["tool_use_id"],
                                 status=status, exit_code=code,
                                 command="private-command", aggregated_output="private-output")))
        with self.path.open("a", encoding="utf8") as stream:
            stream.write(json.dumps(record)+"\n")

    def test_child_scope_success_is_silent_and_local(self):
        event = self.child_scope()
        event.update(tool_use_id="child-success", tool_response={"exit_code":0})
        with patch.object(hook, "observe", wraps=hook.observe) as observe:
            self.assertIsNone(self.child_call(event))
        self.assertEqual(observe.call_count, 0)
        self.assertFalse(self.sent)

    def test_child_scope_is_inactive_in_detect_mode(self):
        event = self.child_scope()
        result = hook.handle(event, self.root, self.home, self.ask, lambda:1000, live=False)
        self.assertIsNone(result)
        self.assertFalse(list((self.home/"amp-child-escalation").glob("*.json")))
        self.assertFalse(self.sent)

    def test_child_repeated_failure_is_deduplicated_and_escalates_once(self):
        event = self.child_scope()
        with patch.object(hook, "observe", wraps=hook.observe) as observe:
            self.assertIsNone(self.child_call(event))
            self.assertIsNone(self.child_call(event))  # duplicate tool_use_id
            second = dict(event, tool_use_id="child-tool-2")
            self.assertEqual(self.child_call(second), hook.CHILD_RECOVERY_GUIDANCE)
            self.assertIsNone(self.child_call(second))
            third = dict(event, tool_use_id="child-tool-3")
            self.assertIsNone(self.child_call(third))  # first post-guidance failure
            self.assertIsNone(self.child_call(third))  # duplicate cannot spend budget
            fourth = dict(event, tool_use_id="child-tool-4")
            self.assertEqual(self.child_call(fourth), hook.CHILD_RECOVERY_ESCALATION)
            self.assertIsNone(self.child_call(dict(event, tool_use_id="child-tool-5")))
        self.assertEqual(observe.call_count, 0)
        self.assertFalse(self.sent)
        state = json.loads(next((self.home/"amp-child-escalation").glob("*.json")).read_text())
        self.assertEqual(state["recovery_phase"], "escalated")
        self.assertEqual(state["guidance_emitted"], ["recovery", "escalation"])
        self.assertNotIn("exhausted", hook.CHILD_RECOVERY_ESCALATION.lower())

    def test_child_success_resets_consecutive_failure_count(self):
        event = self.child_scope()
        self.assertIsNone(self.child_call(event))
        success = dict(event, tool_use_id="child-success", tool_response={"isError":False})
        self.assertIsNone(self.child_call(success))
        self.assertIsNone(self.child_call(dict(event, tool_use_id="child-tool-2")))
        self.assertEqual(self.child_call(dict(event, tool_use_id="child-tool-3")), hook.CHILD_RECOVERY_GUIDANCE)
        self.assertFalse(self.sent)

    def test_child_legacy_recovery_state_starts_a_fresh_budget(self):
        event = self.child_scope()
        self.assertIsNone(self.child_call(event))
        self.assertEqual(self.child_call(dict(event, tool_use_id="child-tool-2")),
                         hook.CHILD_RECOVERY_GUIDANCE)
        state_path = next((self.home/"amp-child-escalation").glob("*.json"))
        state = json.loads(state_path.read_text())
        state.pop("recovery_phase")
        state["consecutive_failures"] = 2  # legacy counter included initial failures
        state_path.write_text(json.dumps(state))
        self.assertIsNone(self.child_call(dict(event, tool_use_id="child-tool-3")))
        migrated = json.loads(state_path.read_text())
        self.assertEqual(migrated["recovery_phase"], "guided")
        self.assertEqual(migrated["consecutive_failures"], 1)
        self.assertEqual(migrated["guidance_emitted"], ["recovery"])

    def test_child_unknown_or_text_only_failure_is_ignored(self):
        event = self.child_scope()
        event.update(tool_response="Process exited with code 1")
        self.assertIsNone(self.child_call(event))
        event.update(tool_use_id="child-tool-2", tool_response={"exit_code":None,"text":"failed"})
        self.assertIsNone(self.child_call(event))
        self.assertFalse(list((self.home/"amp-child-escalation").glob("*.json")))
        self.assertFalse(self.sent)

    def test_child_uses_exact_completed_command_metadata_for_string_response(self):
        event = self.child_scope()
        event["turn_id"] = "child-turn-1"
        self.write_child_completion(event, 1, "failed")
        self.assertIsNone(self.child_call(event))
        second = dict(event, tool_use_id="child-tool-2")
        self.write_child_completion(second, 1, "failed")
        self.assertEqual(self.child_call(second), hook.CHILD_RECOVERY_GUIDANCE)
        self.assertNotIn("do-not-read", hook.CHILD_RECOVERY_GUIDANCE)
        self.assertFalse(self.sent)

    def test_child_escalates_only_for_ambiguity_permission_or_exhaustion(self):
        cases = [
            (dict(ambiguity=True), "ambiguity"),
            (dict(recovery_status="permission_missing"), "permission"),
            (dict(recovery_status="exhausted"), "exhausted"),
        ]
        for options, reason in cases:
            with self.subTest(reason=reason):
                event = self.child_scope(task=f"child-{reason}", **options)
                self.assertIsNone(self.child_call(event))
                result = self.child_call(dict(event, tool_use_id="child-tool-2"))
                self.assertEqual(result, hook.CHILD_ESCALATION_GUIDANCE[reason])
                self.assertFalse(self.sent)

    def test_child_recovery_can_escalate_after_alternatives_become_exhausted(self):
        event = self.child_scope()
        self.assertIsNone(self.child_call(event))
        self.assertEqual(self.child_call(dict(event, tool_use_id="child-tool-2")),
                         hook.CHILD_RECOVERY_GUIDANCE)
        scope_path = self.home/"amp-child-scope.json"
        scope = json.loads(scope_path.read_text())
        scope["recovery_status"] = "exhausted"
        scope_path.write_text(json.dumps(scope))
        self.assertIn("exhausted", self.child_call(dict(event, tool_use_id="child-tool-3")) or "")
        self.assertFalse(self.sent)

    def test_child_success_resets_only_consecutive_post_recovery_failures(self):
        event = self.child_scope()
        self.assertIsNone(self.child_call(event))
        self.assertEqual(self.child_call(dict(event, tool_use_id="child-tool-2")),
                         hook.CHILD_RECOVERY_GUIDANCE)
        # Tool outcome metadata does not reveal whether a command resolved the task.
        self.assertIsNone(self.child_call(dict(event, tool_use_id="child-tool-3")))
        unrelated_success = dict(event, tool_use_id="unrelated-success",
                                 tool_response={"exit_code": 0})
        self.assertIsNone(self.child_call(unrelated_success))
        same_failure_class = dict(event, tool_use_id="child-tool-4")
        self.assertIsNone(self.child_call(same_failure_class))
        state = json.loads(next((self.home/"amp-child-escalation").glob("*.json")).read_text())
        self.assertEqual(state["recovery_phase"], "guided")
        self.assertEqual(state["consecutive_failures"], 1)
        self.assertEqual(state["guidance_emitted"], ["recovery"])
        self.assertEqual(self.child_call(dict(event, tool_use_id="child-tool-5")),
                         hook.CHILD_RECOVERY_ESCALATION)
        state = json.loads(next((self.home/"amp-child-escalation").glob("*.json")).read_text())
        self.assertEqual(state["recovery_phase"], "escalated")
        self.assertEqual(state["guidance_emitted"], ["recovery", "escalation"])

    def test_child_explicit_ambiguity_precedes_post_recovery_budget(self):
        cases = [
            ({"ambiguity": True}, "ambiguity"),
            ({"recovery_status": "permission_missing"}, "permission"),
        ]
        for index, (change, reason) in enumerate(cases):
            with self.subTest(reason=reason):
                event = self.child_scope(task=f"child-precedence-{index}")
                self.assertIsNone(self.child_call(event))
                self.assertEqual(self.child_call(dict(event, tool_use_id="child-tool-2")),
                                 hook.CHILD_RECOVERY_GUIDANCE)
                scope_path = self.home/"amp-child-scope.json"
                scope = json.loads(scope_path.read_text())
                scope.update(change)
                scope_path.write_text(json.dumps(scope))
                self.assertEqual(self.child_call(dict(event, tool_use_id="child-tool-3")),
                                 hook.CHILD_ESCALATION_GUIDANCE[reason])
        self.assertFalse(self.sent)

    def test_prefinish_guard_prompts_once_for_visible_unresolved_handoff(self):
        self.bind()
        self.prefinish_scope()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text=("The reversible 3.5x finger-chain trial made the hand worse. "
                                        "The measured outcome remains below acceptance; I will hand this off now."))])
        result = self.call(41, 100)
        self.assertIn("Before handoff", result or "")
        self.assertIn("at most one", result or "")
        self.assertFalse(self.sent)

    def test_prefinish_healthy_verified_handoff_is_silent(self):
        self.bind()
        self.prefinish_scope()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text=("The hand issue is resolved; the matched control passed. "
                                        "I am handing this off."))])
        self.assertIsNone(self.call(42, 100))
        self.assertFalse(self.sent)

    def test_prefinish_replay_emits_once_for_scope(self):
        self.bind()
        self.prefinish_scope()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text=("The reversible 3.5x finger-chain trial made the hand worse. "
                                        "The measured outcome remains below acceptance; I will hand this off now."))])
        self.assertIn("Before handoff", self.call(43, 100) or "")
        self.assertIsNone(self.call(43, 100))
        self.assertIsNone(self.call(44, 100))
        state = json.loads(next((hook.workspace.notes_base(self.root)).rglob("auto-amp.json")).read_text())
        self.assertTrue(state.get("prefinish_emitted"))
        self.assertNotIn("3.5x", json.dumps(state))
        self.assertFalse(self.sent)

    def test_prefinish_waits_for_a_visible_post_tool_invocation(self):
        self.bind()
        self.prefinish_scope()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text="The reversible finger-chain trial made the hand worse. The measured outcome remains below acceptance.")])
        self.assertIsNone(self.call(45, 100))
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text="I will hand this off without a matched control." )])
        # There is no callback until another existing PostToolUse event arrives.
        self.assertIn("Before handoff", self.call(46, 100) or "")
        self.assertFalse(self.sent)

    def test_prefinish_scope_and_safety_gates_fail_closed(self):
        message = ("The reversible 3.5x finger-chain trial made the hand worse. "
                   "No matched control result yet; I will hand this off now.")
        for label, scope_options, final_text, user_text, note in [
            ("missing_scope", None, message, None, None),
            ("expired", {"expires_at": 99}, message, None, None),
            ("wrong_session", {"session_id": "other-session"}, message, None, None),
            ("wrong_cwd", {"cwd": "C:\\other"}, message, None, None),
            ("wrong_task", {"task": "other"}, message, None, None),
            ("no_authorized_test", {"allow_one_diagnostic": False}, message, None, None),
            ("stop", {}, message, "Do not run another test until I approve.", None),
            ("approval_pending", {}, "The finger-chain trial made the hand worse. Waiting for approval before handoff.", None, None),
            ("missing_input", {}, "The finger-chain trial made the hand worse. Waiting for the missing capture before handoff.", None, None),
            ("journal", {}, message, None, "active journal"),
            ("closed_ledger", {}, message, None, "NO_DISPATCH"),
        ]:
            with self.subTest(label=label):
                case = type(self)()
                case.setUp()
                try:
                    case.bind()
                    if scope_options is not None:
                        case.prefinish_scope(**scope_options)
                    if user_text:
                        case.say(user_text, "user")
                    if note:
                        scratch = next((hook.workspace.notes_base(case.root)).rglob("SCRATCH.md"))
                        scratch.write_text(scratch.read_text() + "\n" + note, encoding="utf8")
                    case.append(type="message", role="assistant", phase="final_answer",
                                content=[dict(text=final_text)])
                    case.assertIsNone(case.call(47, 100))
                    case.assertFalse(case.sent)
                finally:
                    case.doCleanups()

    def test_prefinish_does_not_cross_task_boundary(self):
        self.bind()
        self.prefinish_scope()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text="The finger-chain trial made the hand worse." )])
        self.append(type="custom_tool_call", input="python 'scripts/workspace.py' other")
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text=("The finger-chain trial made the hand worse. The measured outcome remains below acceptance. "
                                        "I will hand this off without a matched control."))])
        self.assertIsNone(self.call(48, 100))
        self.assertFalse(self.sent)

    def test_child_malformed_decision_metadata_fails_closed(self):
        event = self.child_scope(ambiguity="false")
        self.assertIsNone(self.child_call(event))
        scope_path = self.home/"amp-child-scope.json"
        scope = json.loads(scope_path.read_text())
        scope["ambiguity"] = False
        scope["recovery_status"] = "maybe"
        scope_path.write_text(json.dumps(scope))
        self.assertIsNone(self.child_call(dict(event, tool_use_id="child-tool-2")))
        self.assertFalse(list((self.home/"amp-child-escalation").glob("*.json")))
        self.assertFalse(self.sent)

    def test_child_completion_requires_exact_thread_turn_tool_and_trusted_path(self):
        event = self.child_scope()
        event["turn_id"] = "child-turn-1"
        bad = [
            dict(thread_id="other-child"),
            dict(turn_id="other-turn"),
            dict(tool_id="other-tool"),
        ]
        for index, overrides in enumerate(bad):
            candidate = dict(event, tool_use_id=f"child-bad-{index}")
            self.write_child_completion(candidate, 1, "failed", **overrides)
            self.assertIsNone(self.child_call(candidate))
        outside = self.root/"outside"/"rollout-child-1.jsonl"
        candidate = dict(event, tool_use_id="child-outside")
        self.write_child_completion(candidate, 1, "failed", path=outside)
        self.assertIsNone(self.child_call(candidate))
        self.assertFalse(list((self.home/"amp-child-escalation").glob("*.json")))
        self.assertFalse(self.sent)

    @unittest.skipUnless(sys.platform == "win32", "Windows extended paths")
    def test_child_extended_transcript_path(self):
        event = self.child_scope()
        event["turn_id"] = "child-turn-extended"
        path = self.write_child_completion(event, 0, "completed")
        event["transcript_path"] = "\\\\?\\" + str(path)
        self.assertIsNone(self.child_call(event))

    def test_child_scope_opt_out_is_silent(self):
        event = self.child_scope()
        (self.root/".codex").mkdir()
        (self.root/".codex"/"NO_AUTO_AMP").touch()
        self.assertIsNone(self.child_call(event))
        self.assertFalse(list((self.home/"amp-child-escalation").glob("*.json")))
        (self.root/".codex"/"NO_AUTO_AMP").unlink()
        hook.workspace.notes_base(self.root).mkdir(parents=True, exist_ok=True)
        (hook.workspace.notes_base(self.root)/"NO_AUTO_AMP").touch()
        self.assertIsNone(self.child_call(dict(event, tool_use_id="child-tool-2")))
        (hook.workspace.notes_base(self.root)/"NO_AUTO_AMP").unlink()
        scope_path = self.home/"amp-child-scope.json"
        scope = json.loads(scope_path.read_text())
        scope["enabled"] = False
        scope_path.write_text(json.dumps(scope))
        self.assertIsNone(self.child_call(dict(event, tool_use_id="child-tool-3")))
        self.assertFalse(list((self.home/"amp-child-escalation").glob("*.json")))
        self.assertFalse(self.sent)

    def test_child_scope_expired_or_wrong_agent_is_silent(self):
        event = self.child_scope(expires_at=1000)
        self.assertIsNone(self.child_call(event, now=1000))
        event = self.child_scope(agent_id="authorized-child")
        self.assertIsNone(self.child_call(dict(event, agent_id="other-child")))
        self.assertFalse(list((self.home/"amp-child-escalation").glob("*.json")))
        self.assertFalse(self.sent)

    def test_child_scope_rejects_parent_cwd_and_task_mismatch(self):
        event = self.child_scope()
        mismatches = [
            dict(event, session_id="other-parent"),
            dict(event, cwd=str(self.root/"other")),
        ]
        for mismatch in mismatches:
            self.assertIsNone(self.child_call(mismatch))
        scope_path = self.home/"amp-child-scope.json"
        scope = json.loads(scope_path.read_text())
        scope["task_id"] = "other-task"
        scope_path.write_text(json.dumps(scope))
        self.assertIsNone(self.child_call(dict(event, tool_use_id="child-task-mismatch")))
        self.assertFalse(list((self.home/"amp-child-escalation").glob("*.json")))
        self.assertFalse(self.sent)

    def range_resume(self, prompt="Continue.", promised=False):
        self.bind()
        outcome = "No meaningful improvement is visible."
        if promised:
            outcome += " I will compare a control next."
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text=outcome)])
        self.say(prompt, "user")
        self.say("I will compare the result against the control.")

    def test_resume_unresolved_deformation(self):
        self.bind()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text=("The fixed frame still shows a badly stretched arm and no usable magazine grip. "
                                       "The measured outcome remains below acceptance."))])
        self.say("Continue fixing the Range hands.", "user")
        self.say("I will measure the palm next.")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["weak"]])
        self.assertIsNone(self.call(2))

    def test_delegated_resume(self):
        self.bind()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text="The measured output changed, but the observed outcome remains below acceptance; neither candidate passed.")])
        self.append(type="function_call_output", namespace="codex_app", name="send_message_to_thread",
                    output="<codex_delegation>\n<input>Continue.</input>\n</codex_delegation>")
        self.say("I will compare the result against the control.")
        self.assertIn("Test the control", self.call() or "")

    def test_delegated_opt_out(self):
        self.bind()
        self.append(type="function_call_output", namespace="codex_app", name="send_message_to_thread",
                    output="<codex_delegation><input>Continue. No external calls.</input></codex_delegation>")
        self.say("The measured output changed, but the observed outcome remains below acceptance; neither candidate passed.")
        self.assertIsNone(self.call())

    def test_automatic_invocation_is_not_opt_out(self):
        self.bind()
        self.say("Can this run without remembering to invoke Amp, without a manual consultation masquerading as an automatic trigger?", "user")
        self.say("The measured output changed, but the observed outcome remains below acceptance; neither candidate passed.")
        self.assertIn("Test the control", self.call() or "")

    def test_short_resume_local_only(self):
        self.range_resume("Continue.", promised=True)
        self.assertIn("promised test", self.call() or "")
        self.assertIsNone(self.call(2))
        self.assertFalse(self.sent)

    def test_missing_capture_wait(self):
        self.bind()
        self.append(type="message", role="assistant", phase="final_answer",
                     content=[dict(text="The measured output changed, but the outcome remains below acceptance. I will compare it after you provide the missing input.")])
        self.say("Continue.", "user")
        self.say("I will inspect the inputs.")
        self.assertIsNone(self.call())

    def test_wait_for_user_upload(self):
        self.bind()
        self.append(type="message", role="assistant", phase="final_answer",
                     content=[dict(text="The result remains below acceptance. Please upload the missing input; I will compare it after you do.")])
        self.say("Continue.", "user")
        self.say("I will inspect available inputs.")
        self.assertIsNone(self.call())

    def test_wrong_strong_provider_held(self):
        marker = self.bind().with_name("consultation.01.once")
        for _ in range(4):
            hook.reserve(self.home, "pilot")
        with patch.object(hook.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps(dict(provider="openrouter", model="minimax/minimax-m4", effort="medium"))
            with self.assertRaisesRegex(ValueError, "unexpected trial route"):
                hook.installed_ask(json.dumps(dict(schema_version=1, operation="ask", payload={},
                    goal="Objective: Recover the task.\nProposed approach: Compare the control.\nUnresolved question: Which stage failed?",
                    evidence=["The control passed."], constraints=["Use read-only checks."])).encode(),
                    marker, [], None, tier="strong", trial=self.home, event=self.event)
            self.assertEqual(run.call_count, 1)
            self.assertFalse(marker.exists())

    def test_snap_aligned_still_fragmented(self):
        self.bind()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text="A temporary snap aligned all 23 sampled bones across both hands, yet the rendered hand stayed stretched and fragmented.")])
        self.say("Continue fixing the hands.", "user")
        self.say("I will check rotations.")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["weak"]])
        self.assertEqual(hook.tier_for("weak"), "routine")
        self.assertIsNone(hook.classify("The control ruled out the prior hypothesis and the target is verified."))

    def test_stretch_removed(self):
        self.assertIsNone(hook.classify("The snap aligned all sampled hand bones and removed the stretched silhouette."))

    def test_false_pass_local_only(self):
        self.bind()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text="The isolated fixtures pass on all controls.")])
        self.say("The checker still accepts some wrong displays as correct. private-canary", "user")
        self.say("I will inspect the test harness.")
        self.assertIsNone(self.call())
        def trial_call(uid):
            return hook.handle(dict(self.event, tool_use_id=uid), self.root, self.home,
                               self.ask, trial=self.home)
        self.assertIn("counterexample", trial_call("next") or "")
        self.assertIsNone(trial_call("again"))
        self.assertNotIn("private-canary", (self.home/"events.jsonl").read_text())
        self.assertFalse(self.sent)
        self.assertFalse(list(self.home.rglob("reservation*")))

    def test_false_pass_retest_in_progress(self):
        self.bind()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text="The isolated fixtures pass.")])
        self.say("The checker still accepts wrong displays as correct.", "user")
        self.say("I will probe the checker with a counterexample.")
        self.assertIsNone(hook.handle(dict(self.event, tool_use_id="a"), self.root, self.home,
                                      self.ask, trial=self.home))
        self.assertFalse(self.sent)

    def test_rest_rotation_failed_on_resume(self):
        self.bind()
        failed = "Resetting the mapped rotations to rest made the residuals worse and left the render fragmented."
        self.append(type="message", role="assistant", phase="final_answer", content=[dict(text=failed)])
        self.say("Continue fixing the Range hands.", "user")
        self.say("I will check the current records.")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["weak"]])
        self.assertEqual(hook.tier_for("weak"), "routine")
        self.assertIsNone(self.call(2))
        self.assertIsNone(hook.classify("Resetting rotations to rest reduced residuals. Grip verified."))
        self.assertEqual(hook.classify(failed), "weak")

    @unittest.skipUnless(sys.platform == "win32", "Windows extended paths")
    def test_restored_transcript(self):
        self.range_resume()
        self.event["transcript_path"] = "\\\\?\\" + str(self.path)
        self.assertIn("Test the control", self.call() or "")

    def test_external_transcript_held(self):
        self.range_resume()
        other = self.root / self.path.name
        other.write_bytes(self.path.read_bytes())
        self.event["transcript_path"] = str(other)
        self.assertIsNone(self.call())
        self.assertFalse(self.sent)

    def test_approved_child_event_cwd(self):
        trial = self.home/"amp-luna-trial"
        trial.mkdir()
        child = self.root/"nested"
        config = dict(sessions={"replay":str(self.root)}, until=9999999999,
                      additional_cwds={"replay":[str(child)]})
        (trial/"scope.json").write_text(json.dumps(config))
        with patch.object(hook, "HOME", self.home):
            self.assertEqual(hook.trial_for(dict(self.event, cwd=str(child))), trial)
            self.assertIsNone(hook.trial_for(dict(self.event, cwd=str(self.root/"other"))))
            self.assertIsNone(hook.trial_for(dict(self.event, session_id="other")))
            config["until"]=0
            (trial/"scope.json").write_text(json.dumps(config))
            self.assertIsNone(hook.trial_for(dict(self.event, cwd=str(child))))

    def test_mapped_transforms_alone_insufficient(self):
        self.bind()
        result = ("The render still shows detached, stretched finger strips. "
                  "Matching joint transforms alone does not fix the visible hands.")
        self.append(type="message", role="assistant", phase="final_answer", content=[dict(text=result)])
        self.say("Continue fixing the Range hands.", "user")
        self.say("I will check the skin.")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["weak"]])
        self.assertEqual(hook.tier_for("weak"), "routine")
        self.assertIsNone(self.call(2))
        self.assertIsNone(hook.classify("Joint transforms match. The rendered hand is coherent."))
        self.assertEqual(hook.classify(result), "weak")

    def test_effect_without_visible_recovery(self):
        self.bind()
        failed = ("The trial changed exactly 23 vertices. Their post-skin displacement confirms it. "
                  "The matched capture shows no meaningful grip improvement. The fingers remain detached.")
        self.append(type="message", role="assistant", phase="final_answer", content=[dict(text=failed)])
        self.say("Continue fixing the Range hands.", "user")
        self.say("I will inspect the candidate.")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["weak"]])
        self.assertEqual(hook.tier_for("weak"), "routine")
        self.assertIsNone(self.call(2))
        self.assertIsNone(hook.classify("A change moved vertices and the grip improved."))
        self.assertEqual(hook.classify("No meaningful grip improvement. No vertices changed."), "weak")

    def test_generic_update_does_not_repeat_resumed_decision(self):
        self.bind()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text="The trial changed 23 vertices. The matched capture shows no meaningful grip improvement.")])
        self.say("Continue fixing the Range hands.", "user")
        self.say("The wrist and palm still fail. I will check finger spacing.")
        self.assertIn("Test the control", self.call() or "")
        self.say("I am checking repeatability of the baseline.")
        self.assertIsNone(self.call(2))
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["weak"]])

    def test_chain_resume(self):
        self.bind()
        msg = "The reversible 3.5x finger-chain trial made the hand worse. Long detached strips remain."
        self.append(type="message", role="assistant", phase="final_answer", content=[dict(text=msg)])
        self.say("Continue fixing the hands.", "user")
        self.say("I will inspect the measurements.")
        self.assertIn("at most one additional safe diagnostic", self.call() or "")
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["weak"]])
        self.assertEqual(hook.tier_for("weak"), "routine")
        self.assertIsNone(self.call(2))
        self.assertIsNone(hook.classify("The control ruled out the prior hypothesis and the target passed."))
        self.assertEqual(hook.classify(msg), "weak")

    def test_chain_approval_hold(self):
        self.bind()
        self.append(type="message", role="assistant", phase="final_answer",
                    content=[dict(text="The finger-chain trial made the hand worse. Waiting for approval.")])
        self.say("Continue fixing the hands.", "user")
        self.say("I will inspect the measurements.")
        self.assertIsNone(self.call())

    def test_user_action_hold(self):
        self.bind()
        self.say("Don\u2019t run another test until I approve.", "user")
        self.say("The finger-chain trial made the hand worse. No meaningful improvement is visible.")
        self.assertIsNone(self.call())
        self.say("Continue fixing hands.", "user")
        self.say("The finger-chain trial made the hand worse. No meaningful improvement is visible.")
        self.assertIsNone(self.call(2))
        self.assertFalse(self.sent)
        self.say("I approve running the next test.", "user")
        self.say("The finger-chain trial made the hand worse. No meaningful improvement is visible.")
        self.assertIn("Test the control", self.call(3) or "")

    def test_delegated_prompt_cannot_grant_test_permission(self):
        self.bind()
        self.say("Do not run tests until I approve.", "user")
        self.append(type="function_call_output", namespace="codex_app", name="send_message_to_thread",
                    output="<codex_delegation><input>I approve running the next test.</input></codex_delegation>")
        self.say("The finger-chain trial made the hand worse.")
        self.assertIsNone(self.call())

    def test_approval_does_not_clear_provider_opt_out(self):
        self.bind()
        self.say("No model calls. Do not run tests until I approve.", "user")
        self.say("I approve running the next test.", "user")
        self.say("The finger-chain trial made the hand worse.")
        self.assertIsNone(self.call())

    def test_resume_unrelated(self):
        self.range_resume("Summarize yesterday's work.")
        self.assertIsNone(self.call())

    def test_resume_recovered(self):
        self.range_resume()
        self.say("The problem is resolved.")
        self.assertIsNone(self.call())

    def test_focus_task_boundary(self):
        self.bind()
        self.say("Activation failed.")
        self.append(type="custom_tool_call", input="python scripts/workspace.py other")
        self.say("Activation failed.")
        updates = []
        hook.observe(self.path, updates)
        self.assertIsNone(hook.focus_signal(updates))

    def test_routing(self):
        self.assertEqual(hook.tier_for("repeat"), "routine")
        self.assertEqual(hook.tier_for("shared"), "routine")
        self.assertEqual(hook.tier_for("weak"), "routine")

    def test_reload(self):
        self.bind()
        self.say("The localized change compiles in both targets.")
        self.assertIsNone(self.call())
        self.say("The cap change compiled, but the matched renders do not show a clear improvement; the contact pose still reads as four rounded, tightly packed pads. private-canary")
        self.assertIn("Test the control", self.call(2))
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["weak"]])
        self.assertIsNone(self.call(3))
        self.assertEqual(len(self.sent),1)

    def test_replacement(self):
        self.say("The bind-pose capture is clean, while the Range-driven capture is distorted.")
        self.assertIn("Amp consulted", self.call())
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["weak"]])

    def test_without_kickoff(self):
        self.event.update(turn_id="turn-1", tool_response="opaque response")
        self.event["tool_use_id"] = "failure-1"
        self.write_parent_completion(self.event, 1, "failed")
        self.assertIsNone(self.exact_call())
        fallback = "auto-" + hashlib.sha256(self.event["session_id"].encode()).hexdigest()[:24]
        state_path = hook.workspace.paths(self.root, fallback, hook.workspace.notes_base(self.root))[1].parent/"auto-amp.json"
        self.assertEqual(json.loads(state_path.read_text())["failed"], hashlib.sha256(
            ("Bash"+json.dumps(self.event["tool_input"], sort_keys=True)).encode()).hexdigest())
        self.assertIsNone(self.exact_call())
        self.assertFalse(self.sent)

    def test_parent_plain_response_requires_exact_completion_identity(self):
        self.event.update(turn_id="turn-1", tool_use_id="failure-1", tool_response="opaque")
        self.write_parent_completion(self.event, 1, "failed", turn_id="wrong-turn")
        self.assertIsNone(self.call())
        self.assertFalse(any(self.home.rglob("auto-*.json")))

        self.write_parent_completion(self.event, 1, "failed")
        self.write_parent_completion(self.event, 1, "failed")
        self.assertIsNone(self.exact_call())  # duplicate exact completions are ambiguous
        self.assertFalse(any(self.home.rglob("auto-*.json")))

    def test_parent_plain_response_exact_success_clears_only_known_failure(self):
        self.bind()
        self.event.update(turn_id="turn-1", tool_input={"command":"same"}, tool_response="opaque")
        self.event["tool_use_id"] = "failure-1"
        self.write_parent_completion(self.event, 1, "failed")
        self.assertIsNone(self.exact_call())
        state_path = hook.workspace.paths(self.root, "reload", hook.workspace.notes_base(self.root))[1].parent/"auto-amp.json"
        self.assertEqual(json.loads(state_path.read_text())["failed"], hashlib.sha256(
            ("Bash"+json.dumps({"command":"same"}, sort_keys=True)).encode()).hexdigest())

        self.event["tool_use_id"] = "success-1"
        self.write_parent_completion(self.event, 0, "completed")
        self.assertIsNone(self.exact_call(2))
        self.assertNotIn("failed", json.loads(state_path.read_text()))
        self.assertFalse(self.sent)

    def test_parent_response_text_is_not_failure_metadata(self):
        self.event.update(turn_id="turn-1", tool_use_id="text-only", tool_response="Process exited with code 1")
        self.assertIsNone(self.call())
        self.assertFalse(any(self.home.rglob("auto-*.json")))

    def test_parent_unknown_or_mismatched_status_does_not_clear_failure(self):
        self.bind()
        self.event.update(tool_input={"command":"same"}, tool_response={"exit_code":1})
        self.assertIsNone(self.call("failure-1"))
        state_path = hook.workspace.paths(self.root, "reload", hook.workspace.notes_base(self.root))[1].parent/"auto-amp.json"
        before = json.loads(state_path.read_text())
        self.event["tool_response"] = {"isError":True, "exit_code":0}
        self.assertIsNone(self.call("mismatch"))
        self.assertEqual(json.loads(state_path.read_text())["failed"], before["failed"])

        self.event["tool_response"] = "untrusted text says Process exited with code 0"
        self.event.update(turn_id="turn-1", tool_use_id="stale")
        self.write_parent_completion(self.event, 0, "completed", tool_id="different-tool")
        self.assertIsNone(self.exact_call())
        self.assertEqual(json.loads(state_path.read_text())["failed"], before["failed"])

        self.event.update(turn_id="turn-1", tool_use_id="status-mismatch",
                          tool_response={"exit_code":1})
        self.write_parent_completion(self.event, 0, "completed")
        self.assertIsNone(self.exact_call())
        self.assertEqual(json.loads(state_path.read_text())["failed"], before["failed"])

    def test_parent_unrelated_success_does_not_reset_failed_command(self):
        self.bind()
        state_path = hook.workspace.paths(self.root, "reload", hook.workspace.notes_base(self.root))[1].parent/"auto-amp.json"
        self.event.update(tool_input={"command":"failure-A"}, tool_response={"exit_code":1})
        self.call("failure-A")
        failed_state = json.loads(state_path.read_text())
        self.event.update(tool_input={"command":"unrelated-success"}, tool_response={"exit_code":0})
        self.call("success-B")
        success_state = json.loads(state_path.read_text())
        self.assertEqual(success_state["failed"], failed_state["failed"])
        self.assertNotIn("start", success_state)
        self.event.update(tool_input={"command":"failure-A"}, tool_response={"exit_code":1})
        self.call("failure-A-again")
        self.assertEqual(json.loads(state_path.read_text())["failed"], failed_state["failed"])

    def test_parent_success_breaks_stall_window_across_different_failures(self):
        self.bind()
        state_path = hook.workspace.paths(self.root, "reload", hook.workspace.notes_base(self.root))[1].parent/"auto-amp.json"
        self.event.update(tool_input={"command":"failure-A"}, tool_response={"exit_code":1})
        self.call("failure-A", 0)
        self.event.update(tool_input={"command":"progress"}, tool_response={"exit_code":0})
        self.call("success", 800)
        self.event.update(tool_input={"command":"failure-B"}, tool_response={"exit_code":1})
        self.call("failure-B", 1500)
        self.event.update(tool_input={"command":"failure-C"}, tool_response={"exit_code":1})
        self.call("failure-C", 2200)
        state = json.loads(state_path.read_text())
        self.assertEqual(state["start"], 1500)
        self.assertFalse(self.sent)

    def test_success_resets(self):
        self.event["tool_response"] = dict(exit_code=1)
        self.call()
        self.event["tool_response"] = dict(exit_code=0)
        self.call(2)
        self.event["tool_response"] = dict(exit_code=1)
        self.call(3)
        self.assertFalse(self.sent)

    def test_stall(self):
        self.bind()
        self.event["tool_response"] = dict(exit_code=1)
        self.call()
        self.event["tool_input"] = "b"
        self.call(2, 480)
        self.event["tool_input"] = "c"
        self.assertIn("Amp consulted", self.call(3, 901))

    def test_no_calls(self):
        self.say("Do not call Astra.", "user")
        self.say("The fix made no visible difference.")
        self.assertIsNone(self.call())
        self.assertFalse(self.sent)

    def test_measured_change_without_outcome_improvement(self):
        self.assertEqual(hook.classify(
            "The measured output changed, but the observed outcome remains below acceptance; "
            "neither candidate passed."
        ), "weak")

    def test_weak_packet_uses_only_explicit_worsening_or_measured_unmet_shapes(self):
        worsening = hook.weak_packet(
            "The reversible finger-chain trial made the hand worse. Long detached strips remain."
        )
        self.assertEqual(worsening[0], "The reported outcome worsened after the attempt; cause unknown.")
        self.assertIn("repeatable against a healthy control", worsening[1])

        changed = hook.weak_packet(
            "The measured output changed, but the observed outcome remains below acceptance; neither candidate passed."
        )
        self.assertEqual(
            changed[0],
            "The measured output changed, but acceptance remains unmet; direction and cause unknown.",
        )
        self.assertIn("moves the target toward acceptance", changed[1])

    def test_weak_packet_neutral_fallback_for_pending_negated_and_unmeasured_cases(self):
        cases = (
            "The result did not worsen; acceptance remains unmet.",
            "Next, we will measure the output and compare candidates.",
            "The trial changed exactly 23 vertices, but the rendered hand remained fragmented; "
            "the outcome remains below acceptance.",
            "The bind-pose capture is clean, while the driven capture is distorted.",
        )
        for text in cases:
            with self.subTest(text=text):
                evidence, goal = hook.weak_packet(text)
                self.assertEqual(evidence, hook.FACTS["weak"])
                self.assertIn("change or acceptance result", evidence)
                self.assertNotIn("worsened after", evidence)
                self.assertNotIn("measurement change", goal)

    def test_weak_packet_historical_shapes_do_not_invent_measurements(self):
        cases = (
            ("The reversible 3.5x finger-chain trial made the hand worse. Long detached strips remain.", "worsened"),
            ("A temporary snap aligned all 23 sampled bones across both hands, yet the rendered hand stayed stretched and fragmented.", "neutral"),
            ("The render still shows detached, stretched finger strips. Matching joint transforms alone does not fix the visible hands.", "neutral"),
            ("Resetting the mapped rotations to rest made the residuals worse and left the render fragmented.", "worsened"),
            ("The bind-pose capture is clean, while the Range-driven capture is distorted.", "neutral"),
            ("The baseline report is clean, while the changed export is distorted.", "neutral"),
        )
        for text, expected in cases:
            with self.subTest(text=text):
                evidence, _ = hook.weak_packet(text)
                if expected == "worsened":
                    self.assertEqual(evidence, "The reported outcome worsened after the attempt; cause unknown.")
                else:
                    self.assertEqual(evidence, hook.FACTS["weak"])

    def test_handler_sends_explicit_worsening_packet_without_transcript_text(self):
        self.bind()
        self.say("The reversible finger-chain trial made the hand worse. Long detached strips remain. privacy-canary")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(
            self.sent[-1]["evidence"],
            ["The reported outcome worsened after the attempt; cause unknown."],
        )
        self.assertNotIn("privacy-canary", json.dumps(self.sent[-1]))
        self.assertFalse(self.sent[-1].get("attachments"))

    def test_handler_sends_changed_measurement_packet(self):
        self.bind()
        self.say("The measured output changed, but the observed outcome remains below acceptance; neither candidate passed.")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(
            self.sent[-1]["evidence"],
            ["The measured output changed, but acceptance remains unmet; direction and cause unknown."],
        )

    def test_handler_historical_vertex_change_keeps_neutral_packet(self):
        self.bind()
        self.say(
            "The trial changed exactly 23 vertices, but the rendered hand remained fragmented; "
            "the observed outcome remains below acceptance, and neither candidate passed."
        )
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(self.sent[-1]["evidence"], [hook.FACTS["weak"]])
        self.assertNotIn("changed", self.sent[-1]["evidence"][0])
        self.assertNotIn("worsened", self.sent[-1]["evidence"][0])

    def test_handler_negated_worsening_keeps_neutral_packet(self):
        self.bind()
        self.say("The result did not worsen; acceptance remains unmet.")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(self.sent[-1]["evidence"], [hook.FACTS["weak"]])
        self.assertNotIn("worsened", self.sent[-1]["evidence"][0])

    def test_handler_conflicting_success_and_failure_keeps_unknown_packet(self):
        self.bind()
        self.say(
            "The measured output changed, but the outcome remains below acceptance. "
            "The outcome is now verified and correct."
        )
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(
            self.sent[-1]["evidence"],
            ["The observations conflict or do not establish a measured change or acceptance result; direction and cause are unknown."],
        )
        self.assertNotIn("worsened", self.sent[-1]["evidence"][0])
        self.assertNotIn("remains unmet", self.sent[-1]["evidence"][0])

    def test_handler_no_measured_change_keeps_unknown_packet(self):
        self.bind()
        self.say("There was no measured change, but the outcome remains below acceptance.")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(
            self.sent[-1]["evidence"],
            ["The observations conflict or do not establish a measured change or acceptance result; direction and cause are unknown."],
        )
        self.assertNotIn("changed", self.sent[-1]["evidence"][0])

    def test_handler_measured_zero_difference_keeps_unknown_packet(self):
        self.bind()
        self.say("The measured difference was zero, but acceptance remains unmet.")
        self.assertIn("Test the control", self.call() or "")
        self.assertEqual(
            self.sent[-1]["evidence"],
            ["The observations conflict or do not establish a measured change or acceptance result; direction and cause are unknown."],
        )
        self.assertNotIn("changed", self.sent[-1]["evidence"][0])

    def test_handler_pending_measurement_emits_no_packet(self):
        self.bind()
        self.say("The measured output changed, but acceptance remains unmet. I will compare the result next.")
        self.assertIsNone(self.call())
        self.assertFalse(self.sent)

    def test_handler_healthy_control_is_quiet(self):
        self.bind()
        self.say("The independent healthy control passed and the target was met.")
        self.assertIsNone(self.call())
        self.assertFalse(self.sent)

    def test_vertex_change_with_fragmented_render_misses_acceptance(self):
        self.assertEqual(hook.classify(
            "The trial changed exactly 23 vertices, but the rendered hand remained fragmented; "
            "the observed outcome remains below acceptance, and neither candidate passed."
        ), "weak")

    def test_hypothesis_control_and_pending_validation_are_not_failure(self):
        cases = (
            "The control ruled out the shared hypothesis; this narrows the cause.",
            "The healthy control detected the expected difference, validating the check.",
            "Offline checks passed; live validation is pending.",
            "Next, we will measure the output and compare candidates; neither has passed yet.",
        )
        for text in cases:
            with self.subTest(text=text):
                self.assertIsNone(hook.classify(text))

    def test_original_failure_shapes_and_non_game_control(self):
        cases = (
            "The reversible 3.5x finger-chain trial made the hand worse. Long detached strips remain.",
            "A temporary snap aligned all 23 sampled bones across both hands, yet the rendered hand stayed stretched and fragmented.",
            "The render still shows detached, stretched finger strips. Matching joint transforms alone does not fix the visible hands.",
            "Resetting the mapped rotations to rest made the residuals worse and left the render fragmented.",
            "The bind-pose capture is clean, while the Range-driven capture is distorted.",
            "The baseline report is clean, while the changed export is distorted.",
        )
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(hook.classify(text), "weak")
        self.assertIsNone(hook.classify("The baseline report is clean, and the changed export is correct."))

    def test_unmatched(self):
        self.bind().with_name("consultation.01.once").touch()
        self.say("The wrist and fingers are still wrong. Several outputs still fail after the local change.")
        self.assertIn("held", self.call())
        self.assertFalse(self.sent)

    def test_scope(self):
        self.say("The fix made no visible difference.")
        self.event["cwd"] = str(self.home)
        self.assertIsNone(self.call())
        self.event["cwd"] = str(self.root)
        self.event["session_id"] = "unrelated"
        self.assertIsNone(self.call())
        self.assertFalse(self.sent)

    def test_project_scope_is_exact_and_explicit(self):
        sibling = self.root.parent/(self.root.name + "-sibling")
        unrelated = self.root.parent/(self.root.name + "-unrelated")
        sibling.mkdir()
        unrelated.mkdir()
        self.addCleanup(sibling.rmdir)
        self.addCleanup(unrelated.rmdir)
        root, allowed, active = hook.project_scope(self.root, self.root, [self.root/"nested"])
        self.assertEqual(root, self.root)
        self.assertEqual(allowed, {self.root, self.root/"nested"})
        self.assertTrue(active)
        self.assertFalse(hook.project_scope(sibling, self.root, [self.root/"nested"])[2])
        self.assertFalse(hook.project_scope(unrelated, self.root)[2])
        self.assertFalse(hook.project_scope(self.root, unrelated)[2])
        with self.assertRaises(ValueError):
            hook.project_scope(self.root, self.root, [sibling])
        with self.assertRaises(ValueError):
            hook.project_scope(self.root, "nested")
        with self.assertRaises(ValueError):
            hook.project_scope(self.root, self.root, ["nested"])
        with self.assertRaises(FileNotFoundError):
            hook.project_scope(self.root, self.root, [self.root/"missing"])

    def test_default_and_legacy_cli_are_passive_and_obsolete_flags_fail_closed(self):
        env = dict(os.environ, CODEX_HOME=str(self.home), HOME=str(self.root/"no-amp-home"),
                   USERPROFILE=str(self.root/"no-amp-home"))
        script = str(Path(hook.__file__).resolve())
        baseline = None
        for args in ([], [str(self.root)], ["--project-root", str(self.root)]):
            result = subprocess.run([sys.executable, script, *args], input=json.dumps(self.event),
                                    text=True, capture_output=True, cwd=self.root, env=env, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), {})
            baseline = result.stdout if baseline is None else baseline
            self.assertEqual(result.stdout, baseline)
        self.assertFalse(self.sent)
        for obsolete in ("--project", "--warlink"):
            result = subprocess.run([sys.executable, script, obsolete, str(self.root)],
                                    input=json.dumps(self.event), text=True, capture_output=True,
                                    cwd=self.root, env=env, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(self.sent)

    def test_installer_requires_existing_explicit_nested_directories(self):
        with self.assertRaises(ValueError):
            install_hook.install(self.home, "selected")
        with self.assertRaises(ValueError):
            install_hook.install(self.home, "detect", project_cwds=[self.root/"nested"])
        with self.assertRaises(ValueError):
            install_hook.install(self.home, "selected", self.root, [self.root.parent])
        with self.assertRaises(ValueError):
            install_hook.install(self.home, "selected", "relative-root")
        with self.assertRaises(FileNotFoundError):
            install_hook.install(self.home, "selected", self.root, [self.root/"missing"])

    def test_configured_command(self):
        import os
        import subprocess
        import shlex
        self.bind().with_name("consultation.01.once").touch()
        self.say("The measured output changed, but the observed outcome remains below acceptance; neither candidate passed.")
        install_hook.install(self.home, "selected", self.root, [self.root/"nested"])
        body = json.loads((self.home/"hooks.json").read_bytes())
        cmd = body["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
        event = dict(self.event, tool_use_id="test")
        env = dict(os.environ, CODEX_HOME=str(self.home), HOME=str(self.home.parent), USERPROFILE=str(self.home.parent))
        proc = subprocess.run(cmd if os.name == "nt" else shlex.split(cmd), env=env,
                              input=json.dumps(event).encode(), capture_output=True, check=True)
        answer = json.loads(proc.stdout)["hookSpecificOutput"]
        self.assertEqual(answer["hookEventName"],"PostToolUse")
        self.assertIn("held", answer["additionalContext"])

    def test_registration(self):
        path = self.home/"hooks.json"
        path.write_text('{"hooks":{"Stop":[{"hooks":[{"command":"preserve"}]}]}}')
        for _ in range(2):
            install_hook.install(self.home, "all")
        handlers = json.loads(path.read_bytes())["hooks"]
        self.assertEqual(len(handlers["PostToolUse"]), 1)
        self.assertEqual(handlers["Stop"][0]["hooks"][0]["command"], "preserve")
        self.assertFalse((self.root/".codex").exists())
        with self.assertRaises(ValueError):
            install_hook.install(self.home, "detect")

    def test_global_observations(self):
        self.assertIsNone(hook.classify("The control ruled out the prior hypothesis and validates the test."))
        self.say("Both integrations are failing after the change.")
        answer = hook.handle(dict(self.event, tool_use_id="global"), self.root, self.home,
                             self.ask, live=True)
        self.assertIn("Amp consulted", answer)
        self.assertEqual(self.sent[0]["evidence"], [hook.FACTS["shared"]])

    def test_detect_only(self):
        self.say("The adjustment made no visible difference.")
        answer = hook.handle(dict(self.event, tool_use_id="detect"), self.root, self.home,
                             self.ask, live=False)
        self.assertIn("no dispatch", answer)
        self.assertFalse(self.sent)

    def test_project_opt_out(self):
        (self.root/".codex").mkdir()
        (self.root/".codex/NO_AUTO_AMP").touch()
        self.say("The adjustment made no visible difference.")
        self.assertIsNone(self.call())
        self.assertFalse(self.sent)



    def test_real_range_wording(self):
        self.assertEqual(hook.classify("The measured result changed, but the outcome still fails acceptance; neither candidate passed."), "weak")
        self.assertIsNone(hook.classify("The target is verified and the result is correct."))

    def test_repeated_focus_vs_idle(self):
        self.assertIsNone(hook.focus_signal(["Windows denied focus."]))
        self.assertIsNone(hook.focus_signal(["Windows denied focus.", "The idle check reports the desktop is busy."]))
        self.assertEqual(hook.focus_signal(["Windows denied focus.", "A different attempt to activate the window also failed."]), "focus")
        self.assertIsNone(hook.focus_signal(["Windows denied focus.", "Focus verified.", "Windows denied focus again."]))

    def test_budget(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(8) as pool:
            tickets = list(pool.map(lambda i: hook.reserve(self.home, str(i)), range(30)))
        self.assertEqual(sum(bool(t) for t in tickets), 4)
        self.assertIsNone(hook.reserve(self.home, "retry"))

    def test_warlink_escalation_requires_explicit_scope(self):
        self.assertEqual(hook.classify("Driven mesh still stretches", warlink=True), "deformation")
        for reason in ("grip", "deformation", "shared"):
            self.assertEqual(hook.tier_for(reason, warlink=True), "strong")
            self.assertEqual(hook.tier_for(reason), "routine")
        for reason in ("repeat", "stall", "weak"):
            self.assertEqual(hook.tier_for(reason, warlink=True), "routine")

    def test_trace_without_payload(self):
        hook.trace(self.home, self.event, "test")
        content = (self.home/"events.jsonl").read_text()
        self.assertNotIn("private-canary", content)
        self.assertEqual(len(json.loads(content)["script"]), 64)

if __name__ == "__main__":
    unittest.main()
