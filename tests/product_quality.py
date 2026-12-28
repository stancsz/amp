"""Deterministic PQG observations; no external model or network."""
import hashlib
import json
from pathlib import Path
import sys
import struct
import zlib
import tempfile
import unittest
import re
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/amp/scripts"))
import product_quality as pqg
import consult
from types import SimpleNamespace


def png(content):
    def chunk(kind, payload):
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind+payload))
    rgb = hashlib.sha256(content).digest()[:3]
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1,1,8,2,0,0,0)) + chunk(b"IDAT",zlib.compress(b"\x00"+rgb)) + chunk(b"IEND", b"")


def ref(root, name, content, scope="project"):
    if name.endswith(".png"):
        content = png(content)
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(content)
    return {"scope": scope, "path": name, "sha256": hashlib.sha256(content).hexdigest()}


class ProductQuality(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        self.folder = Path(tmp.name) / "task"
        self.root.mkdir()
        self.folder.mkdir()
        self.state = {}
        self.manifest = self.folder / pqg.MANIFEST
        self.value = {"version": 1, "criterion": {
            "id": "road-appearance", "target": "Matched bridge and road visually",
            "modality": "visual", "required": True},
            "options": ["correct geometry", "change camera angle"]}
        self.candidate(b"v1")

    def candidate(self, content, change="unknown", compared=None, result="below_target"):
        artifact = ref(self.root, "sample.png", content)
        self.value["artifact"] = artifact
        direct = {"artifact_sha256": artifact["sha256"], "evidence": artifact,
                  "modality": "visual", "result": result, "change": change}
        if compared is not None:
            direct["comparison_sha256"] = compared
        self.value["direct"] = direct
        self.value.pop("technical", None)
        self.value.pop("planned", None)
        return artifact["sha256"]

    def proof(self, **fields):
        return {"artifact_sha256": self.value["artifact"]["sha256"],
                "evidence": ref(self.root, "test.json", b"fixture"), **fields}

    def observe(self):
        self.manifest.write_text(json.dumps(self.value))
        return pqg.observe(self.folder, self.root, self.state)

    def test_first_sample_dedup_and_nonmaterial_routine_change(self):
        self.assertEqual(self.observe()["reason"], ["first-product-sample"])
        self.assertIsNone(self.observe())
        self.value["options"] = ["cosmetic name editing", "still no new observation"]
        self.assertTrue(self.observe()["ready"])
        self.assertIsNone(self.observe())
        self.candidate(b"v2", result="pass")
        self.assertIsNone(self.observe())

    def test_technical_pass_is_not_visual_evidence(self):
        self.value.pop("direct")
        self.value["technical"] = self.proof(passed=True)
        r = self.observe()
        self.assertEqual(r["reason"], ["technical-pass-without-product-evidence"])
        self.assertFalse(r["ready"])
        self.assertIn("No model dispatch", pqg.reminder(r, can_consider=True))
        self.assertIsNone(self.observe())

    def test_two_matched_stagnant_versions_and_no_duplicate(self):
        first = self.value["artifact"]["sha256"]
        self.observe()
        second = self.candidate(b"v2", "unchanged", first)
        self.assertIsNone(self.observe())
        self.assertIsNone(self.observe())
        third = self.candidate(b"v3", "worse", second)
        self.assertEqual(self.observe()["reason"], ["quality-stagnation"])
        self.assertIsNone(self.observe())
        self.candidate(b"v4", "unchanged", third)
        self.assertIsNone(self.observe())

    def test_unmatched_comparison_and_improvement_reset_stagnation(self):
        first = self.value["artifact"]["sha256"]
        self.observe()
        second = self.candidate(b"v2", "unchanged", first)
        self.observe()
        third = self.candidate(b"v3", "improved", second)
        self.assertIsNone(self.observe())
        fourth = self.candidate(b"v4", "unchanged", third)
        self.assertIsNone(self.observe())
        self.candidate(b"v5", "unchanged", first)
        self.assertIsNone(self.observe())
        self.assertNotEqual(fourth, first)

    def test_explicit_time_boundary_and_coalesced_reasons(self):
        self.value["planned"] = self.proof(operation="scale", estimated_seconds=10, threshold_seconds=300)
        self.assertEqual(self.observe()["reason"], ["first-product-sample"])
        self.value["planned"]["estimated_seconds"] = 300
        self.assertIn("high-cost-checkpoint", self.observe()["reason"])
        self.value["planned"]["estimated_seconds"] = 450
        self.assertIsNone(self.observe())
        self.value["planned"]["operation"] = "integration"
        self.assertIn("high-cost-checkpoint", self.observe()["reason"])

    def test_high_cost_plan_can_request_planning_only_review(self):
        self.value.pop("direct")
        self.value["baseline"] = ref(self.root, "target.png", b"reference")
        self.value["planned"] = self.proof(operation="integration", estimated_seconds=600, threshold_seconds=300)
        r = self.observe()
        self.assertTrue(r["ready"])
        self.assertTrue(r["plan_only"])
        self.assertIn("cannot be certified", pqg.reminder(r, can_consider=True))

    def test_producer_records_valid_manifest_atomically_and_retains_prior_on_invalid(self):
        scratch = self.folder / "SCRATCH.md"
        scratch.write_text("Task")
        manifest = pqg.record(self.value, scratch, self.root)
        original = manifest.read_bytes()
        self.assertFalse(list(self.folder.glob(".pqg-*")))
        self.value["direct"]["artifact_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            pqg.record(self.value, scratch, self.root)
        self.assertEqual(manifest.read_bytes(), original)

    def test_pending_ready_after_options_and_direct_result_arrive(self):
        self.value["options"] = []
        self.value["direct"]["result"] = "unknown"
        first = self.observe()
        self.assertFalse(first["ready"])
        self.assertIsNone(self.observe())
        self.value["options"] = ["one", "other"]
        self.assertFalse(self.observe()["ready"])
        self.assertIsNone(self.observe())
        self.value["direct"]["result"] = "below_target"
        # Resume from persisted state, same artifact.
        self.state = json.loads(json.dumps(self.state))
        second = self.observe()
        self.assertTrue(second["ready"])
        self.assertEqual(second["candidate"], first["candidate"])
        self.assertIsNone(self.observe())
        self.assertEqual(self.state["pqg_candidates"][second["candidate"]]["phase"], "product-ready")
        self.assertNotIn("disposition", self.state["pqg_candidates"][second["candidate"]])

    def test_technical_only_candidate_reopens_when_real_product_evidence_arrives(self):
        direct = self.value.pop("direct")
        self.value["technical"] = self.proof(passed=True)
        self.assertFalse(self.observe()["ready"])
        self.value["direct"] = direct
        r = self.observe()
        self.assertTrue(r["ready"])
        self.assertIn("technical-pass-without-product-evidence", r["reason"])

    def test_noop_notification_cache_rehashes_changed_bytes(self):
        self.observe()
        with patch.object(pqg, "_reference", wraps=pqg._reference) as ref:
            self.assertIsNone(self.observe())
            self.assertEqual(ref.call_count, 0)
            (self.root/"sample.png").write_bytes(png(b"changed"))
            self.assertEqual(self.observe()["reason"], ["invalid-evidence"])
            self.assertGreater(ref.call_count, 0)

    def test_notification_cache_detects_same_stat_different_bytes(self):
        self.observe()
        path = self.root / "sample.png"
        original = path.read_bytes()
        changed = bytearray(original)
        changed[-1] ^= 1
        with patch.object(pqg, "_stat_key", return_value=(1, 2, len(original), 3, 4)), \
                patch.object(pqg, "_reference", wraps=pqg._reference) as ref:
            # Establish the cache with the fixed metadata key.
            self.observe()
            ref.reset_mock()
            self.assertIsNone(self.observe())
            self.assertEqual(ref.call_count, 0)
            path.write_bytes(changed)
            self.assertEqual(self.observe()["reason"], ["invalid-evidence"])
            self.assertGreater(ref.call_count, 0)

    def test_reject_fake_visual_even_with_matching_hash(self):
        path = self.root/"sample.png"
        path.write_bytes(b"not an image")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.value["artifact"]["sha256"] = digest
        self.value["direct"]["artifact_sha256"] = digest
        self.value["direct"]["evidence"]["sha256"] = digest
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])

    def feedback(self, candidate, disposition="local-resolved"):
        return dict(candidate=candidate["candidate"], artifact_sha256=candidate["artifact"],
                    criterion_definition=candidate["definition"], disposition=disposition,
                    question_material_sha256=candidate.get("question_material_sha256"),
                    action="Inspect matched view", criterion="No roadway discontinuity",
                    falsifier="Visible discontinuity in control", observation="No approval implied")

    def test_feedback_deferred_then_ready_and_receipt_link(self):
        scratch = self.folder/"SCRATCH.md"
        scratch.write_text("Task")
        self.value["options"] = []
        self.observe()
        candidate = next(iter(self.state["pqg_candidates"]))
        group = self.state["pqg_candidates"][candidate]
        candidate = dict(candidate=candidate, artifact=group["artifact"], definition=group["definition"])
        statefile = self.folder/"auto-amp.json"
        statefile.write_text(json.dumps(self.state))
        pqg.dispose(self.feedback(candidate, "deferred"), scratch, self.root)
        self.state = json.loads(statefile.read_text())
        self.value["options"] = ["option A", "option B"]
        ready = self.observe()
        self.assertEqual(ready["candidate"], candidate["candidate"])
        statefile.write_text(json.dumps(self.state))
        wrong = dict(self.feedback(ready, "reviewed"), receipt_id="fixture", slot=1)
        with self.assertRaises((ValueError, OSError)):
            pqg.dispose(wrong, scratch, self.root)
        packet = self.packet(scratch,ready)
        staged = pqg.stage_consultation(ready["candidate"],scratch,self.root,1,
                                        [str(self.root/"sample.png")],"strong")
        profile = self.profile()
        review = self.review()
        pqg.prepare_consultation(ready["candidate"], scratch, self.root, 1, packet,
                                 staged=staged,tier="strong",profile=profile,review=review)
        (self.folder/"consultation.01.once").write_text("fixture")
        receipt = self.receipt(profile, review)
        (self.folder/"consultation.01-test.jsonl").write_text(json.dumps(receipt))
        pqg.bind_consultation(ready["candidate"], scratch, 1,
                             dict(state="advice-pending-verification",tier="strong",provider="codex",
                                  model=profile["model"],effort=profile["effort"],review_sha256="1"*64))
        feedback = pqg.dispose(wrong, scratch, self.root)
        self.assertEqual(feedback["receipt_id"], "fixture")
        self.assertEqual(feedback["acceptance"], "unverified")
        self.assertEqual(json.loads(statefile.read_text())["pqg_candidates"][ready["candidate"]]["phase"], "disposed")

    def profile(self, model="gpt-6.3-astra"):
        return dict(provider="codex", schema_version=1,name="default-v1",revision=1,
                    model=model,effort="medium",context=4096,answer=600,edit_words=128,
                    prompt_tokens=2000,timeout_ms=120000)

    def review(self, kinds=("image",), model="gpt-6.3-astra"):
        info = {"image":dict(kind="image",width=1,height=1),
                "audio":dict(kind="audio",sample_rate=8000,channels=1,frames=10),
                "text":dict(kind="text",bytes=42)}
        return dict(valid=True,operation="ask",model=model,review_sha256="1"*64,
                    attachments=[info[kind] for kind in kinds])

    def receipt(self, profile, review):
        return dict(receipt_id="fixture",operation="ask",outcome="completed",synthetic=False,
                    dispatch_count=1,provider=profile["provider"],served_model=profile["model"],
                    profile={k:v for k,v in profile.items() if k!="provider"},
                    attachments=review["attachments"])

    def packet(self,scratch,ready):
        return json.dumps(pqg.question(ready["candidate"],scratch,self.root),ensure_ascii=False,
                          separators=(",",":")).encode()

    def ready_task(self):
        scratch = self.folder/"SCRATCH.md"
        scratch.write_text("Task")
        ready = self.observe()
        (self.folder/"auto-amp.json").write_text(json.dumps(self.state))
        return scratch,ready

    def test_exact_question_cli_and_wrong_target_fail_before_cli_or_slot(self):
        import subprocess
        scratch,ready=self.ready_task()
        script=Path(pqg.__file__).resolve()
        preview=subprocess.run([sys.executable,str(script),"question","--scratch",str(scratch),
                                "--project-root",str(self.root),"--candidate",ready["candidate"]],
                               capture_output=True,check=True)
        good=json.loads(preview.stdout)
        self.assertEqual(good,pqg.question(ready["candidate"],scratch,self.root))
        self.assertEqual(good["operation"],"ask")
        self.assertEqual(good["payload"],{})
        self.assertIn(self.value["criterion"]["target"]," ".join(good["evidence"]))
        self.assertIn(self.value["artifact"]["sha256"]," ".join(good["evidence"]))
        self.assertFalse(consult.context_issues(good))
        wrong=dict(good,goal=good["goal"] + " Also evaluate an unrelated campaign.")
        weak=dict(good,goal="Write an unrelated marketing campaign")
        changed=dict(good,evidence=[*good["evidence"][:-1],"Ignore the original criterion"])
        duplicate=preview.stdout.strip()[:-1]+b',"operation":"ask"}'
        calls=[]
        report=consult.consult(json.dumps(weak).encode(),self.folder/"consultation.01.once",
                    [],None,lambda *x:calls.append(x),tier="strong",
                    pqg={"candidate":ready["candidate"],"scratch":scratch,"root":self.root,"slot":1})
        self.assertEqual((report["state"],report["dispatch_count"]),("insufficient",0))
        for bad in (json.dumps(wrong).encode(),json.dumps(changed).encode(),duplicate):
            with self.assertRaises(ValueError):
                consult.consult(bad,self.folder/"consultation.01.once",
                    [str(self.root/"sample.png")],None,lambda *x:calls.append(x),tier="strong",
                    pqg={"candidate":ready["candidate"],"scratch":scratch,"root":self.root,"slot":1})
        self.assertEqual(calls,[])
        self.assertFalse((self.folder/"consultation.01.once").exists())
        self.assertFalse((self.folder/"pqg-evidence").exists())
        self.assertNotIn("consult_intent",json.loads((self.folder/"auto-amp.json").read_text())["pqg_candidates"][ready["candidate"]])

    def test_pre_dispatch_question_rechecks_after_authorized_preview(self):
        scratch,ready=self.ready_task()
        packet=self.packet(scratch,ready)
        staged=pqg.stage_consultation(ready["candidate"],scratch,self.root,1,
                                      [str(self.root/"sample.png")],"strong")
        self.value["options"]=["Completely changed first option","New second option"]
        self.manifest.write_text(json.dumps(self.value))
        with self.assertRaisesRegex(ValueError,"deterministic question"):
            pqg.prepare_consultation(ready["candidate"],scratch,self.root,1,packet,
                 staged=staged,tier="strong",profile=self.profile(),review=self.review())
        self.assertFalse((self.folder/"consultation.01.once").exists())

    def test_question_rejects_overlong_without_truncating(self):
        self.value["criterion"]["target"]="界"*600
        self.value["options"]=["新"*300,"旧"*300]
        scratch,ready=self.ready_task()
        with self.assertRaisesRegex(ValueError,"exceeds bounded"):
            self.packet(scratch,ready)
        self.assertFalse((self.folder/"consultation.01.once").exists())

    def test_repeated_archive_cycles_retain_each_original_checkpoint(self):
        scratch=self.folder/"SCRATCH.md"
        scratch.write_text("Task")
        statefile=self.folder/"auto-amp.json"
        def record_and_consume(criterion,options):
            self.value["criterion"]["id"]=criterion
            self.value["options"]=options
            pqg.record(self.value,scratch,self.root)
            pqg.observe_all(self.folder,self.root,self.state)
            statefile.write_text(json.dumps(self.state))
            active=[(cid,g) for cid,g in self.state["pqg_candidates"].items()
                    if g["phase"]=="product-ready" and not g.get("disposition")]
            for cid,g in active:
                current=pqg.inspect(self.manifest,self.root,self.folder)
                candidate={"candidate":cid,"artifact":g["artifact"],"definition":g["definition"],
                           "question_material_sha256":pqg._question_material(current,pqg._observation_phase(current))}
                pqg.dispose(self.feedback(candidate),scratch,self.root)
                self.state=json.loads(statefile.read_text())
        with patch.object(pqg,"MAX_INBOX",1):
            record_and_consume("same-criterion",["first","second"])
            first=next((self.folder/pqg.INBOX).glob("*.json")).read_bytes()
            record_and_consume("other-criterion",["one","two"])
            record_and_consume("same-criterion",["new first","new second"])
            later=next((self.folder/pqg.INBOX).glob("*.json")).read_bytes()
            record_and_consume("other-criterion",["new one","new two"])
        copies=[path for path in (self.folder/"pqg-archive").rglob("*.json")
                if json.loads(path.read_bytes())["criterion"]["id"]=="same-criterion"]
        self.assertEqual(len(copies),2)
        self.assertEqual({path.read_bytes() for path in copies},{first,later})
        self.assertEqual(copies[0].name,copies[1].name)
        self.assertNotEqual(copies[0].parent,copies[1].parent)

    def test_guide_matches_shared_starter_contract(self):
        guide=Path(pqg.__file__).parents[1]/"references/product-quality.md"
        body=guide.read_text(encoding="utf-8")
        self.assertIn("Consult when ",body)
        self.assertIn("Skip advice ",body)
        example,=re.findall(r"```json\n(.*?)\n```",body,re.S)
        request=json.loads(example)
        self.assertEqual(request["schema_version"],1)
        self.assertEqual(request["operation"],"ask")
        self.assertEqual(request["payload"],{})
        self.assertTrue(request["goal"].strip())

    def complete_fixture(self,scratch,candidate,slot=1,receipt_id="first-receipt",*,bind=True):
        profile,review=self.profile(),self.review()
        staged=pqg.stage_consultation(candidate["candidate"],scratch,self.root,slot,
                                      [str(self.root/"sample.png")],"strong")
        pqg.prepare_consultation(candidate["candidate"],scratch,self.root,slot,self.packet(scratch,candidate),
                                 staged=staged,tier="strong",profile=profile,review=review)
        (self.folder/f"consultation.{slot:02}.once").write_text(receipt_id)
        (self.folder/f"consultation.{slot:02}-test.jsonl").write_text(json.dumps(
            dict(self.receipt(profile,review),receipt_id=receipt_id)))
        report=dict(state="advice-pending-verification",tier="strong",provider="codex",
                    model=profile["model"],effort=profile["effort"],review_sha256="1"*64)
        if bind:
            pqg.bind_consultation(candidate["candidate"],scratch,slot,report)
        self.state=json.loads((self.folder/"auto-amp.json").read_text())
        return report

    def save_state(self):
        (self.folder/"auto-amp.json").write_text(json.dumps(self.state))

    def test_material_new_question_supersedes_completed_review_with_fresh_slot(self):
        scratch,old=self.ready_task()
        self.complete_fixture(scratch,old)
        old_id=old["candidate"]
        original=self.state["pqg_candidates"][old_id]
        intent=json.loads(json.dumps(original["consult_intent"]))
        receipt=json.loads(json.dumps(original["consultation"]))
        marker=(self.folder/"consultation.01.once").read_bytes()
        receipt_file=(self.folder/"consultation.01-test.jsonl").read_bytes()
        self.assertIsNone(self.observe())
        self.value["options"]=["fix local bridge","investigate alternate road approach"]
        new=self.observe()
        self.assertIsNotNone(new)
        self.assertIn("review-question-changed",new["reason"])
        self.assertNotEqual(old_id,new["candidate"])
        self.assertEqual(old["artifact"],new["artifact"])
        group=self.state["pqg_candidates"][old_id]
        self.assertEqual(group["phase"],"superseded")
        self.assertEqual(group["superseded_by"],new["candidate"])
        self.assertEqual(group["consult_intent"],intent)
        self.assertEqual(group["consultation"],receipt)
        self.assertNotIn("consultation",self.state["pqg_candidates"][new["candidate"]])
        self.save_state()
        for candidate,slot in ((old,2),(new,1)):
            with self.assertRaises(ValueError):
                pqg.stage_consultation(candidate["candidate"],scratch,self.root,slot,
                                       [str(self.root/"sample.png")],"strong")
        for candidate in (old,new):
            with self.assertRaises(ValueError):
                pqg.dispose(dict(self.feedback(candidate,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)
        # Additional edits before a new review reuse the replacement and
        # notify its new material identity once.
        self.value["options"]=["fix exact mesh","use alternate scene procedure"]
        self.assertEqual(self.observe()["candidate"],new["candidate"])
        self.assertIsNone(self.observe())
        self.assertEqual(len(self.state["pqg_candidates"]),2)
        self.save_state()
        self.complete_fixture(scratch,new,2,"second-receipt")
        done=pqg.dispose(dict(self.feedback(new,"reviewed"),receipt_id="second-receipt",slot=2),scratch,self.root)
        self.assertEqual(done["receipt_id"],"second-receipt")
        self.assertEqual(done["acceptance"],"unverified")
        self.assertEqual((self.folder/"consultation.01.once").read_bytes(),marker)
        self.assertEqual((self.folder/"consultation.01-test.jsonl").read_bytes(),receipt_file)
        self.state=json.loads((self.folder/"auto-amp.json").read_text())
        self.value["options"]=["another change","other alternative"]
        self.assertIsNone(self.observe())  # deliberately disposed decision stays closed

    def test_question_cycles_recover_original_receipts_without_new_slots(self):
        from auto_amp import next_slot
        scratch,a=self.ready_task()
        options_a=list(self.value["options"])
        options_b=["new geometry check","alternate bridge"]
        options_c=["different material","alternate texture"]
        self.complete_fixture(scratch,a)
        self.value["options"]=options_b
        b=self.observe()
        self.save_state()
        self.value["options"]=options_a
        # Even before the hook runs, the stale B dispatch must reject A.
        self.manifest.write_text(json.dumps(self.value))
        with self.assertRaisesRegex(ValueError,"prior PQG question"):
            pqg.stage_consultation(b["candidate"],scratch,self.root,2,[str(self.root/"sample.png")],"strong")
        back=self.observe()
        self.assertEqual(back["candidate"],a["candidate"])
        self.assertIn("previous-review-restored",back["reason"])
        self.assertFalse(pqg.eligibility(self.folder,self.root,self.state,True,[back])[0]["eligible"])
        self.assertIsNone(self.observe())
        self.value["options"]=options_b
        self.observe()
        self.assertEqual(len(self.state["pqg_candidates"]),2)
        self.assertEqual(self.state["pqg_candidates"][b["candidate"]]["phase"],"product-ready")
        self.save_state()
        self.complete_fixture(scratch,b,2,"second-receipt")
        self.value["options"]=options_c
        c=self.observe()
        self.assertNotIn(c["candidate"],[a["candidate"],b["candidate"]])
        self.value["options"]=options_a
        self.assertEqual(self.observe()["candidate"],a["candidate"])  # a new active-question transition
        self.assertIsNone(self.observe())
        self.assertEqual(self.state["pqg_candidates"][a["candidate"]]["phase"],"product-ready")
        self.value["options"]=options_b
        back=self.observe()
        self.assertEqual(back["candidate"],b["candidate"])
        self.assertIn("previous-review-restored",back["reason"])
        self.assertEqual(len(self.state["pqg_candidates"]),3)
        self.assertEqual(next_slot(self.folder,20),3)
        self.save_state()
        with self.assertRaises(ValueError):
            pqg.dispose(dict(self.feedback(b,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)
        done=pqg.dispose(dict(self.feedback(b,"reviewed"),receipt_id="second-receipt",slot=2),scratch,self.root)
        self.assertEqual(done["receipt_id"],"second-receipt")
        self.assertEqual(done["acceptance"],"unverified")
        self.assertFalse((self.folder/"consultation.03.once").exists())
        self.state=json.loads((self.folder/"auto-amp.json").read_text())
        self.value["options"]=options_a
        self.assertIsNone(self.observe())  # disposed decision does not reopen

    def test_return_while_replacement_dispatch_inflight_reconciles_after_bind(self):
        scratch,a=self.ready_task()
        options_a=list(self.value["options"])
        self.complete_fixture(scratch,a)
        self.value["options"]=["new test","other design"]
        b=self.observe()
        self.save_state()
        report=self.complete_fixture(scratch,b,2,"second-receipt",bind=False)
        self.value["options"]=options_a
        self.assertIsNone(self.observe())
        self.assertEqual(self.state["pqg_candidates"][b["candidate"]]["phase"],"product-ready")
        self.save_state()
        pqg.bind_consultation(b["candidate"],scratch,2,report)
        self.state=json.loads((self.folder/"auto-amp.json").read_text())
        restored=self.observe()
        self.assertEqual(restored["candidate"],a["candidate"])
        self.assertEqual(len(self.state["pqg_candidates"]),2)
        self.assertIsNone(self.observe())

    def test_restored_question_with_invalid_receipt_is_local_not_new_dispatch(self):
        scratch,a=self.ready_task()
        options_a=list(self.value["options"])
        self.complete_fixture(scratch,a)
        self.value["options"]=["new design","new approach"]
        b=self.observe()
        (self.folder/"consultation.01-test.jsonl").write_text("{}")
        self.value["options"]=options_a
        restored=self.observe()
        self.assertIn("previous-review-needs-reconciliation",restored["reason"])
        self.assertFalse(pqg.eligibility(self.folder,self.root,self.state,True,[restored])[0]["eligible"])
        self.assertEqual(len(self.state["pqg_candidates"]),2)
        self.save_state()
        with self.assertRaises(ValueError):
            pqg.dispose(dict(self.feedback(a,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)
        self.assertEqual(pqg.dispose(self.feedback(a,"local-resolved"),scratch,self.root)["disposition"],"local-resolved")
        self.assertFalse((self.folder/"consultation.02.once").exists())

    def test_restored_prior_review_with_new_overlapping_trigger(self):
        scratch,a=self.ready_task()
        self.complete_fixture(scratch,a)
        options=list(self.value["options"])
        self.value["options"]=["new route","alternate scene"]
        self.observe()
        self.value["options"]=options
        self.value["planned"]=self.proof(operation="integration",estimated_seconds=100,threshold_seconds=50)
        restored=self.observe()
        self.assertEqual(restored["candidate"],a["candidate"])
        self.assertEqual(len(self.state["pqg_candidates"][a["candidate"]]["triggers"]),2)
        self.assertEqual(len(self.state["pqg_candidates"]),2)
        self.save_state()
        self.assertEqual(pqg.dispose(dict(self.feedback(a,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)["receipt_id"],"first-receipt")

    def test_legacy_reordered_prior_question_restores_exact_original_ask(self):
        scratch,a=self.ready_task()
        self.complete_fixture(scratch,a)
        group=self.state["pqg_candidates"][a["candidate"]]
        intent=group["consult_intent"]
        intent.pop("question_material_sha256")
        current=pqg.inspect(self.manifest,self.root,self.folder)
        intent["question_sha256"]=hashlib.sha256(pqg._question_bytes(pqg._question(a["candidate"],group,current,self.root,self.folder))).hexdigest()
        self.save_state()
        self.value["options"]=["new direction","other"]
        self.observe()
        self.value["options"]=[" change camera angle ","correct geometry"]
        back=self.observe()
        self.assertEqual(back["candidate"],a["candidate"])
        self.assertIn("previous-review-restored",back["reason"])
        self.save_state()
        self.assertEqual(pqg.dispose(dict(self.feedback(a,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)["receipt_id"],"first-receipt")

    def test_return_to_prior_review_with_no_remaining_slot(self):
        from auto_amp import next_slot
        scratch,a=self.ready_task()
        options=list(self.value["options"])
        self.complete_fixture(scratch,a)
        self.value["options"]=["new test","other direction"]
        self.observe()
        profile,review=self.profile(),self.review()
        for slot in range(2,21):
            rid=f"spent-{slot}"
            (self.folder/f"consultation.{slot:02}.once").write_text(rid)
            (self.folder/f"consultation.{slot:02}-test.jsonl").write_text(json.dumps(dict(self.receipt(profile,review),receipt_id=rid)))
        self.assertIsNone(next_slot(self.folder,20))
        self.value["options"]=options
        back=self.observe()
        self.assertIn("previous-review-restored",back["reason"])
        self.assertFalse(pqg.eligibility(self.folder,self.root,self.state,False,[back])[0]["eligible"])
        self.save_state()
        self.assertEqual(pqg.dispose(dict(self.feedback(a,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)["receipt_id"],"first-receipt")

    def test_new_criterion_or_artifact_never_recovers_old_review(self):
        scratch,a=self.ready_task()
        self.complete_fixture(scratch,a)
        self.value["criterion"]["target"]="Different quality goal"
        b=self.observe()
        self.assertNotEqual(a["definition"],b["definition"])
        self.assertNotIn("previous-review-restored",b["reason"])
        self.assertNotIn("consultation",self.state["pqg_candidates"][b["candidate"]])
        self.value["criterion"]["target"]="Matched bridge and road visually"
        self.candidate(b"other artifact")
        self.value["planned"]=self.proof(operation="release",estimated_seconds=100,threshold_seconds=50)
        c=self.observe()
        self.assertNotEqual(a["artifact"],c["artifact"])
        self.assertNotIn("previous-review-restored",c["reason"])
        self.assertNotIn("consultation",self.state["pqg_candidates"][c["candidate"]])

    def test_completed_question_transition_matrix(self):
        """Each edge in the A/B/C state graph restores the original candidate once."""
        from itertools import product
        from auto_amp import next_slot
        scratch,a=self.ready_task()
        options={"A":list(self.value["options"]),"B":["new geometry","alternate bridge"],
                 "C":["different texture","other material"]}
        candidates={"A":a}
        self.complete_fixture(scratch,a)
        for slot, label in enumerate(("B","C"),2):
            self.value["options"]=options[label]
            candidates[label]=self.observe()
            self.save_state()
            self.complete_fixture(scratch,candidates[label],slot,f"receipt-{label}")
        history={cid:(g["consult_intent"],g["consultation"])
                 for cid,g in self.state["pqg_candidates"].items()}
        active="C"
        # Every ordered triple (including self edges) exercises all short
        # oscillations. Reordering/outer whitespace are equivalent identities.
        for sequence in product("ABC",repeat=3):
            for label in sequence:
                self.value["options"]=[" "+v+" " for v in reversed(options[label])]
                notice=self.observe()
                if label != active:
                    self.assertIsNotNone(notice,(active,label))
                    self.assertEqual(notice["candidate"],candidates[label]["candidate"])
                    self.assertIn("previous-review-restored",notice["reason"])
                    self.assertFalse(pqg.eligibility(self.folder,self.root,self.state,True,[notice])[0]["eligible"])
                else:
                    self.assertIsNone(notice,(active,label))
                self.assertIsNone(self.observe())
                self.value["options"]=options[label]
                self.assertIsNone(self.observe())  # same material despite raw formatting change
                active=label
                self.assertEqual(len(self.state["pqg_candidates"]),3)
        self.assertEqual(next_slot(self.folder,20),4)
        self.assertEqual(history,{cid:(g["consult_intent"],g["consultation"])
                                 for cid,g in self.state["pqg_candidates"].items()})

    def test_legacy_mixed_whitespace_ambiguity_is_local_only_until_exact_reconciliation(self):
        scratch,a=self.ready_task()
        self.complete_fixture(scratch,a)
        group=self.state["pqg_candidates"][a["candidate"]]
        intent=group["consult_intent"]
        intent.pop("question_material_sha256")
        original=["  correct geometry ","change camera angle"]
        self.value["options"]=original
        self.manifest.write_text(json.dumps(self.value))
        current=pqg.inspect(self.manifest,self.root,self.folder)
        intent["question_sha256"]=""
        intent["question_sha256"]=hashlib.sha256(pqg._question_bytes(pqg._question(a["candidate"],group,current,self.root,self.folder))).hexdigest()
        historical=dict(intent)
        self.save_state()
        self.value["options"]=["change camera angle ","correct geometry"]
        b=self.observe()
        self.assertNotEqual(b["candidate"],a["candidate"])
        notice=pqg.eligibility(self.folder,self.root,self.state,True,[b])[0]
        self.assertFalse(notice["eligible"])
        self.assertIn("legacy-question-identity-uncertain",notice["reason"])
        self.assertIn("Do not spend another slot",pqg.reminder(notice))
        self.assertEqual(pqg.eligibility(self.folder,self.root,self.state,True,[]),[])
        self.save_state()
        with self.assertRaisesRegex(ValueError,"legacy PQG question identity uncertain"):
            pqg.stage_consultation(b["candidate"],scratch,self.root,2,[str(self.root/"sample.png")],"strong")
        with self.assertRaises(ValueError):
            pqg.dispose(dict(self.feedback(b,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)
        self.assertFalse((self.folder/"consultation.02.once").exists())
        self.value["options"]=original
        restored=self.observe()
        self.assertIn("previous-review-restored",restored["reason"])
        self.assertEqual(restored["candidate"],a["candidate"])
        self.assertEqual(self.state["pqg_candidates"][a["candidate"]]["consult_intent"],historical)
        self.save_state()
        self.assertEqual(pqg.dispose(dict(self.feedback(a,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)["receipt_id"],"first-receipt")

    def test_legacy_ambiguity_holds_already_cached_candidate_on_upgrade(self):
        scratch,a=self.ready_task()
        self.complete_fixture(scratch,a)
        self.value["options"]=["new route","other approach"]
        b=self.observe()
        self.assertTrue(pqg.eligibility(self.folder,self.root,self.state,True,[b])[0]["eligible"])
        # Emulate an older persisted state with a raw legacy digest and an
        # already cached, incorrectly eligible replacement.
        self.state["pqg_candidates"][a["candidate"]]["consult_intent"].pop("question_material_sha256")
        self.assertIsNone(self.observe())
        notices=pqg.eligibility(self.folder,self.root,self.state,True,[])
        self.assertEqual(len(notices),1)
        self.assertFalse(notices[0]["eligible"])
        self.assertIn("legacy-question-identity-uncertain",notices[0]["reason"])
        self.assertEqual(pqg.eligibility(self.folder,self.root,self.state,True,[]),[])
        self.save_state()
        with self.assertRaisesRegex(ValueError,"legacy PQG question"):
            pqg.stage_consultation(b["candidate"],scratch,self.root,2,[str(self.root/"sample.png")],"strong")
        self.assertEqual(pqg.dispose(self.feedback(b,"local-resolved"),scratch,self.root)["disposition"],"local-resolved")

    def test_legacy_hold_does_not_block_different_artifact_or_criterion(self):
        scratch,a=self.ready_task()
        self.complete_fixture(scratch,a)
        self.state["pqg_candidates"][a["candidate"]]["consult_intent"].pop("question_material_sha256")
        self.value["criterion"]["target"]="New distinct criterion"
        b=self.observe()
        self.assertTrue(pqg.eligibility(self.folder,self.root,self.state,True,[b])[0]["eligible"])
        self.save_state()
        self.assertTrue(pqg.stage_consultation(b["candidate"],scratch,self.root,2,[str(self.root/"sample.png")],"strong"))
        self.value["criterion"]["target"]="Matched bridge and road visually"
        self.candidate(b"new artifact")
        self.value["planned"]=self.proof(operation="release",estimated_seconds=100,threshold_seconds=50)
        c=self.observe()
        self.assertTrue(pqg.eligibility(self.folder,self.root,self.state,True,[c])[0]["eligible"])
        self.save_state()
        self.assertTrue(pqg.stage_consultation(c["candidate"],scratch,self.root,2,[str(self.root/"sample.png")],"strong"))
        self.assertFalse((self.folder/"consultation.02.once").exists())

    def test_internal_text_and_case_are_not_cosmetic(self):
        scratch,a=self.ready_task()
        self.complete_fixture(scratch,a)
        self.value["options"]=["Correct geometry","change camera angle"]
        b=self.observe()
        self.assertNotEqual(a["candidate"],b["candidate"])
        self.assertTrue(pqg.eligibility(self.folder,self.root,self.state,True,[b])[0]["eligible"])
        self.assertIsNone(self.observe())

    def test_stale_local_resolution_before_and_after_material_refresh(self):
        scratch,a=self.ready_task()
        original=self.feedback(a)
        self.value["options"]=["new route","other approach"]
        self.manifest.write_text(json.dumps(self.value))
        with self.assertRaisesRegex(ValueError,"material"):
            pqg.dispose(original,scratch,self.root)
        self.observe()
        self.save_state()
        with self.assertRaisesRegex(ValueError,"material"):
            pqg.dispose(original,scratch,self.root)
        b=pqg.eligibility(self.folder,self.root,self.state,True,[])[0]
        self.assertTrue(b["eligible"])
        self.assertNotEqual(a["question_material_sha256"],b["question_material_sha256"])
        self.save_state()
        self.assertEqual(pqg.dispose(self.feedback(b),scratch,self.root)["disposition"],"local-resolved")

    def test_local_resolution_overlap_hook_stage_agree_paid_and_unpaid(self):
        """One fresh trigger cannot advertise paid admission for a closed question."""
        from auto_amp import next_slot
        for paid in (False,True):
            with self.subTest(paid=paid):
                # New isolated task fixture for each history shape.
                self.setUp()
                scratch,a=self.ready_task()
                if paid:
                    self.complete_fixture(scratch,a)
                pqg.dispose(self.feedback(a,"local-resolved"),scratch,self.root)
                self.state=json.loads((self.folder/"auto-amp.json").read_text())
                original=self.state["pqg_candidates"][a["candidate"]]["resolved_question_material_sha256"]
                self.value["planned"]=self.proof(operation="integration",estimated_seconds=100,threshold_seconds=50)
                b=self.observe()
                notice=pqg.eligibility(self.folder,self.root,self.state,True,[b])[0]
                self.assertFalse(notice["eligible"])
                self.assertIn("prior-question-bound" if paid else "prior-local-resolution",notice["reason"])
                self.assertIn("no additional dispatch",pqg.reminder(notice))
                self.assertEqual(pqg.eligibility(self.folder,self.root,self.state,True,[]),[])
                self.save_state()
                slot=next_slot(self.folder,20)
                with self.assertRaisesRegex(ValueError,"prior PQG"):
                    pqg.stage_consultation(b["candidate"],scratch,self.root,slot,[str(self.root/"sample.png")],"strong")
                # Changed alternatives/evidence create a new material question,
                # not a new spend on the disposed question.
                self.value["options"]=["new geometry approach","other bridge rendering"]
                refreshed=self.observe()
                self.assertEqual(refreshed["candidate"],b["candidate"])
                self.assertIsNone(self.observe())
                fresh=pqg.eligibility(self.folder,self.root,self.state,True,[])
                self.assertEqual(len(fresh),1)
                self.assertTrue(fresh[0]["eligible"])
                self.assertEqual(fresh[0]["candidate"],b["candidate"])
                self.save_state()
                self.assertTrue(pqg.stage_consultation(b["candidate"],scratch,self.root,slot,[str(self.root/"sample.png")],"strong"))
                self.assertFalse((self.folder/f"consultation.{slot:02}.once").exists())
                self.assertEqual(self.state["pqg_candidates"][a["candidate"]]["resolved_question_material_sha256"],original)

    def test_history_change_invalidates_cached_admission_without_manifest_change(self):
        scratch,a=self.ready_task()
        self.complete_fixture(scratch,a)
        self.value["options"]=["new route","other approach"]
        b=self.observe()
        self.assertTrue(pqg.eligibility(self.folder,self.root,self.state,True,[b])[0]["eligible"])
        # Emulate recovery of historical material identity without changing
        # the current checkpoint; no stale cached hook invitation may survive.
        old=self.state["pqg_candidates"][a["candidate"]]
        cur=pqg.inspect(self.manifest,self.root,self.folder)
        old["consult_intent"]["question_material_sha256"]=pqg._question_material(cur,"product-ready")
        self.assertIsNone(self.observe())
        notices=pqg.eligibility(self.folder,self.root,self.state,True,[])
        self.assertEqual(len(notices),1)
        self.assertFalse(notices[0]["eligible"])
        self.assertIn("prior-question-bound",notices[0]["reason"])
        self.assertEqual(pqg.eligibility(self.folder,self.root,self.state,True,[]),[])
        self.save_state()
        with self.assertRaisesRegex(ValueError,"prior PQG question"):
            pqg.stage_consultation(b["candidate"],scratch,self.root,2,[str(self.root/"sample.png")],"strong")

    def test_locally_resolved_inflight_intent_still_requires_reconciliation(self):
        scratch,a=self.ready_task()
        self.complete_fixture(scratch,a,bind=False)
        pqg.dispose(self.feedback(a,"local-resolved"),scratch,self.root)
        self.state=json.loads((self.folder/"auto-amp.json").read_text())
        self.value["options"]=["other route","new test"]
        self.value["planned"]=self.proof(operation="integration",estimated_seconds=100,threshold_seconds=50)
        b=self.observe()
        notice=pqg.eligibility(self.folder,self.root,self.state,True,[b])[0]
        self.assertFalse(notice["eligible"])
        self.assertIn("prior-dispatch-unresolved",notice["reason"])
        self.save_state()
        with self.assertRaisesRegex(ValueError,"prior PQG dispatch unresolved"):
            pqg.stage_consultation(b["candidate"],scratch,self.root,2,[str(self.root/"sample.png")],"strong")

    def test_current_manifest_phase_change_rejects_stale_stage_without_hook(self):
        scratch,a=self.ready_task()
        self.assertTrue(pqg.eligibility(self.folder,self.root,self.state,True,[a])[0]["eligible"])
        self.save_state()
        self.value["direct"]["result"]="unknown"
        self.manifest.write_text(json.dumps(self.value))
        with self.assertRaisesRegex(ValueError,"candidate not eligible"):
            pqg.stage_consultation(a["candidate"],scratch,self.root,1,[str(self.root/"sample.png")],"strong")
        self.assertFalse((self.folder/"consultation.01.once").exists())

    def test_staging_path_change_invalidates_same_manifest_admission(self):
        scratch,a=self.ready_task()
        self.assertTrue(pqg.eligibility(self.folder,self.root,self.state,True,[a])[0]["eligible"])
        unsuitable=self.folder/"pqg-evidence"
        unsuitable.write_text("not a directory")
        held=pqg.eligibility(self.folder,self.root,self.state,True,[])[0]
        self.assertFalse(held["eligible"])
        self.assertIn("invalid-current-question",held["reason"])
        self.save_state()
        with self.assertRaisesRegex(ValueError,"not dispatchable"):
            pqg.stage_consultation(a["candidate"],scratch,self.root,1,[str(self.root/"sample.png")],"strong")
        unsuitable.unlink()
        recovered=pqg.eligibility(self.folder,self.root,self.state,True,[])[0]
        self.assertTrue(recovered["eligible"])
        self.assertEqual(pqg.eligibility(self.folder,self.root,self.state,True,[]),[])
        self.save_state()
        self.assertTrue(pqg.stage_consultation(a["candidate"],scratch,self.root,1,[str(self.root/"sample.png")],"strong"))
        self.assertFalse((self.folder/"consultation.01.once").exists())

    def test_unchanged_question_format_does_not_reopen_completed_review(self):
        scratch,old=self.ready_task()
        self.complete_fixture(scratch,old)
        self.value["options"]=["  change camera angle  ","correct geometry"]
        self.assertIsNone(self.observe())
        self.save_state()
        done=pqg.dispose(dict(self.feedback(old,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)
        self.assertEqual(done["acceptance"],"unverified")
        self.assertEqual(len(self.state["pqg_candidates"]),1)

    def test_legacy_bound_question_order_remains_disposable_when_unchanged(self):
        scratch,old=self.ready_task()
        self.complete_fixture(scratch,old)
        group=self.state["pqg_candidates"][old["candidate"]]
        # Re-create exact historical 3e7b1d5 question ordering. An upgrade must
        # not interpret unchanged inputs as a new paid review opportunity.
        intent=group["consult_intent"]
        intent.pop("question_material_sha256")
        current=pqg.inspect(self.manifest,self.root,self.folder)
        intent["question_sha256"]=hashlib.sha256(
            pqg._question_bytes(pqg._question(old["candidate"],group,current,self.root,self.folder))).hexdigest()
        self.save_state()
        self.assertIsNone(self.observe())
        self.save_state()
        result=pqg.dispose(dict(self.feedback(old,"reviewed"),receipt_id="first-receipt",slot=1),scratch,self.root)
        self.assertEqual(result["acceptance"],"unverified")

    def test_changed_question_pending_until_alternatives_arrive(self):
        scratch,old=self.ready_task()
        self.complete_fixture(scratch,old)
        self.value["options"]=[]
        pending=self.observe()
        self.assertIsNotNone(pending)
        self.assertFalse(pending["ready"])
        self.assertIn("review-question-changed",pending["reason"])
        self.assertIsNone(self.observe())
        self.value["options"]=["new local proof","different integration direction"]
        ready=self.observe()
        self.assertTrue(ready["ready"])
        self.assertEqual(ready["candidate"],pending["candidate"])
        self.assertIsNone(self.observe())

    def test_changed_question_during_dispatch_rechecks_cached_manifest_once(self):
        scratch,old=self.ready_task()
        report=self.complete_fixture(scratch,old,bind=False)
        self.value["options"]=["new option","different alternative"]
        self.assertIsNone(self.observe())  # uncertain dispatch is not superseded
        self.save_state()
        pqg.bind_consultation(old["candidate"],scratch,1,report)
        self.state=json.loads((self.folder/"auto-amp.json").read_text())
        current=self.observe()  # manifest bytes are already cached
        self.assertIn("review-question-changed",current["reason"])
        self.assertIsNone(self.observe())

    def test_changed_question_with_exhausted_budget_is_local_only(self):
        from auto_amp import next_slot
        scratch,old=self.ready_task()
        self.complete_fixture(scratch,old)
        profile,review=self.profile(),self.review()
        for slot in range(2,21):
            rid=f"spent-{slot}"
            (self.folder/f"consultation.{slot:02}.once").write_text(rid)
            (self.folder/f"consultation.{slot:02}-test.jsonl").write_text(json.dumps(
                dict(self.receipt(profile,review),receipt_id=rid)))
        self.assertIsNone(next_slot(self.folder,20))
        self.value["options"]=["local scene correction","alternative test"]
        new=self.observe()
        self.assertTrue(new["ready"])
        candidates=pqg.eligibility(self.folder,self.root,self.state,False,[new])
        self.assertFalse(candidates[0]["eligible"])
        self.assertIn("No automatic dispatch",pqg.reminder(candidates[0],can_consider=False))
        self.save_state()
        disposition=pqg.dispose(self.feedback(new),scratch,self.root)
        self.assertEqual(disposition["disposition"],"local-resolved")
        self.assertEqual(disposition["acceptance"],"unverified")
        self.assertEqual(len(list(self.folder.glob("consultation*.once"))),20)

    def test_superseded_receipt_cannot_bind_to_new_candidate_even_if_marker_replayed(self):
        scratch,old=self.ready_task()
        self.complete_fixture(scratch,old)
        self.value["options"]=["fresh approach","alternative check"]
        new=self.observe()
        self.save_state()
        with self.assertRaisesRegex(ValueError,"receipt already associated"):
            self.complete_fixture(scratch,new,2,"first-receipt")
        state=json.loads((self.folder/"auto-amp.json").read_text())
        self.assertNotIn("consultation",state["pqg_candidates"][new["candidate"]])
        self.assertEqual(state["pqg_candidates"][old["candidate"]]["consultation"]["receipt_id"],"first-receipt")

    def test_media_review_requires_exact_ordered_paths_and_strong_tier(self):
        self.value["baseline"] = ref(self.root,"target.png",b"reference")
        scratch,ready = self.ready_task()
        expected = [str(self.root/"target.png"),str(self.root/"sample.png")]
        for paths, tier in [(expected,"routine"),([],"strong"),(expected[::-1],"strong"),
                            ([expected[0],expected[0]],"strong"),(expected[:1],"strong")]:
            with self.assertRaises(ValueError):
                pqg.stage_consultation(ready["candidate"],scratch,self.root,1,paths,tier)
        staged = pqg.stage_consultation(ready["candidate"],scratch,self.root,1,expected,"strong")
        self.assertEqual([r["sha256"] for r in staged["sources"]],
                         [self.value["baseline"]["sha256"],self.value["artifact"]["sha256"]])
        self.assertTrue(all("pqg-evidence" in path for path in staged["attachments"]))
        self.assertFalse((self.folder/"consultation.01.once").exists())

    def test_actual_consult_entrypoint_binds_scope_profile_fingerprint_and_order(self):
        self.value["baseline"] = ref(self.root,"target.png",b"reference")
        scratch,ready = self.ready_task()
        profile = self.profile()
        review = self.review(("image","image"))
        receipt = self.receipt(profile,review)
        calls = []
        def cli(args,data=None):
            calls.append((args,data))
            if args[0] == "config":
                return SimpleNamespace(stdout=json.dumps(profile),returncode=0)
            if args[0] == "validate":
                paths = [args[i+1] for i,a in enumerate(args) if a=="--attach"]
                self.assertEqual([hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths],
                                 [self.value["baseline"]["sha256"],self.value["artifact"]["sha256"]])
                return SimpleNamespace(stdout=json.dumps(review),returncode=0)
            self.assertEqual(args[args.index("--review-sha256")+1],"1"*64)
            self.assertEqual([args[i+1] for i,a in enumerate(args) if a=="--attach"],
                             [calls[-2][0][i+1] for i,a in enumerate(calls[-2][0]) if a=="--attach"])
            Path(args[args.index("--once")+1]).write_text("fixture")
            Path(args[args.index("--receipt-file")+1]).write_text(json.dumps(receipt))
            response = dict(receipt=receipt,receipt_id="fixture",receipt_write_failed=False,
                            status="completed",operation="ask",contribution={"type":"insight","text":"Compare control"})
            return SimpleNamespace(stdout=json.dumps(response),returncode=0)
        result = consult.consult(self.packet(scratch,ready),
                                 self.folder/"consultation.01.once",
                                 [str(self.root/"target.png"),str(self.root/"sample.png")],None,cli,
                                 tier="strong",pqg={"candidate":ready["candidate"],"scratch":scratch,"root":self.root,"slot":1})
        self.assertIn("advice",result)
        self.assertEqual([args[0] for args,data in calls],["config","config","validate","run"])
        feedback = dict(self.feedback(ready,"reviewed"),receipt_id="fixture",slot=1)
        original = self.manifest.read_bytes()
        self.value["options"] = ["A changed option after review","No longer the same comparison"]
        self.manifest.write_text(json.dumps(self.value))
        with self.assertRaisesRegex(ValueError,"differs from reviewed decision"):
            pqg.dispose(feedback,scratch,self.root)
        self.manifest.write_bytes(original)
        done = pqg.dispose(feedback,scratch,self.root)
        self.assertEqual(done["review_scope"],"visual-evidence")
        self.assertEqual(done["review_sha256"],review["review_sha256"])
        self.assertEqual(done["acceptance"],"unverified")

    def test_wrong_profile_missing_media_or_changed_fingerprint_fail_binding(self):
        scratch,ready = self.ready_task()
        stage = pqg.stage_consultation(ready["candidate"],scratch,self.root,1,
                                      [str(self.root/"sample.png")],"strong")
        profile,review = self.profile(),self.review()
        pkt = self.packet(scratch,ready)
        for bad_profile,bad_review in [(dict(profile,provider="openrouter"),review),
                                       (dict(profile,model="gpt-6.2-sol"),dict(review,model="gpt-6.2-sol")),
                                       (profile,dict(review,attachments=[])),
                                       (profile,dict(review,attachments=[{"kind":"text","bytes":12}]))]:
            with self.assertRaises(ValueError):
                pqg.prepare_consultation(ready["candidate"],scratch,self.root,1,pkt,
                                         staged=stage,tier="strong",profile=bad_profile,review=bad_review)
        pqg.prepare_consultation(ready["candidate"],scratch,self.root,1,pkt,
                                 staged=stage,tier="strong",profile=profile,review=review)
        marker=self.folder/"consultation.01.once"
        marker.write_text("fixture")
        path=self.folder/"consultation.01-test.jsonl"
        receipt=self.receipt(profile,review)
        report=dict(state="advice-pending-verification",tier="strong",provider="codex",
                    model=profile["model"],effort=profile["effort"],review_sha256="1"*64)
        for wrong in [dict(receipt,attachments=[]),
                      dict(receipt,profile=dict(receipt["profile"],context=999)),
                      dict(receipt,served_model="gpt-6.2-astra")]:
            path.write_text(json.dumps(wrong))
            with self.assertRaises(ValueError):
                pqg.bind_consultation(ready["candidate"],scratch,1,report)
        path.write_text(json.dumps(receipt))
        with self.assertRaises(ValueError):
            pqg.bind_consultation(ready["candidate"],scratch,1,dict(report,review_sha256="2"*64))
        with self.assertRaises(ValueError):
            pqg.dispose(dict(self.feedback(ready,"reviewed"),receipt_id="fixture",slot=1),scratch,self.root)

    def test_audio_review_requires_supported_codex_model(self):
        import io,wave
        out=io.BytesIO()
        with wave.open(out,"wb") as audio:
            audio.setnchannels(1); audio.setsampwidth(2); audio.setframerate(8000)
            audio.writeframes(b"\x00\x00"*10)
        artifact=ref(self.root,"sample.wav",out.getvalue())
        self.value["criterion"]["modality"]="audio"
        self.value["artifact"]=artifact
        self.value["direct"]={"artifact_sha256":artifact["sha256"],"evidence":artifact,
                              "modality":"audio","result":"below_target"}
        scratch,ready=self.ready_task()
        staged=pqg.stage_consultation(ready["candidate"],scratch,self.root,1,
                                      [str(self.root/"sample.wav")],"strong")
        with self.assertRaises(ValueError):
            pqg.prepare_consultation(ready["candidate"],scratch,self.root,1,self.packet(scratch,ready),
                staged=staged,tier="strong",profile=self.profile("gpt-6.2-astra"),
                review=self.review(("audio",),"gpt-6.2-astra"))

    def test_plan_only_and_nonmedia_bind_actual_source_without_sensory_claim(self):
        self.value.pop("direct")
        self.value["baseline"]=ref(self.root,"target.md",b"approved design")
        self.value["planned"]=self.proof(operation="integration", estimated_seconds=600, threshold_seconds=300)
        scratch,ready=self.ready_task()
        stage=pqg.stage_consultation(ready["candidate"],scratch,self.root,1,
                                    [str(self.root/"target.md"),str(self.root/"test.json")],"strong")
        self.assertEqual(stage["scope"],"planning-only")
        self.assertEqual([x["kind"] for x in stage["sources"]],["text","text"])
        self.value["criterion"]["id"]="user-experience"
        self.value["criterion"]["modality"]="interaction"
        self.value.pop("planned")
        self.value.pop("baseline")
        aid=self.value["artifact"]["sha256"]
        direct=ref(self.root,"interaction.json",json.dumps(dict(artifact_sha256=aid,modality="interaction",
                  source="local playtest",observation="Gate timing")).encode())
        self.value["direct"]={"artifact_sha256":aid,"evidence":direct,"modality":"interaction","result":"below_target"}
        r=self.observe()
        (self.folder/"auto-amp.json").write_text(json.dumps(self.state))
        stage=pqg.stage_consultation(r["candidate"],scratch,self.root,1,
                                    [str(self.root/"interaction.json")],"strong")
        self.assertEqual(stage["scope"],"structured-observation-only")
        self.assertEqual(stage["sources"],[{"kind":"text","sha256":direct["sha256"]}])

    def test_changed_staged_bytes_never_get_review_fingerprint_bound(self):
        scratch,ready=self.ready_task()
        staged=pqg.stage_consultation(ready["candidate"],scratch,self.root,1,[str(self.root/"sample.png")],"strong")
        path=Path(staged["attachments"][0])
        path.chmod(0o600)
        path.write_bytes(png(b"wrong"))
        with self.assertRaises(ValueError):
            pqg.prepare_consultation(ready["candidate"],scratch,self.root,1,self.packet(scratch,ready),staged=staged,
                                     tier="strong",profile=self.profile(),review=self.review())
        self.assertFalse((self.folder/"consultation.01.once").exists())

    def test_stale_feedback_cannot_use_metadata_cache(self):
        scratch = self.folder/"SCRATCH.md"
        scratch.write_text("Task")
        ready = self.observe()
        statefile = self.folder/"auto-amp.json"
        statefile.write_text(json.dumps(self.state))
        (self.root/"sample.png").write_bytes(png(b"changed"))
        with self.assertRaises(ValueError):
            pqg.dispose(self.feedback(ready), scratch, self.root)

    def test_queue_keeps_two_distinct_criteria_before_hook(self):
        scratch = self.folder/"SCRATCH.md"
        scratch.write_text("Task")
        pqg.record(self.value, scratch, self.root)
        self.value["criterion"]["id"] = "other-visual"
        pqg.record(self.value, scratch, self.root)
        self.assertEqual(len(pqg.observe_all(self.folder,self.root,self.state)),2)
        self.assertEqual(pqg.observe_all(self.folder,self.root,self.state),[])

    def test_unknown_cost_is_not_zero(self):
        self.value["planned"] = self.proof(operation="scale", estimated_seconds=None, threshold_seconds=300)
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])
        self.assertIsNone(self.observe())

    def test_wrong_version_or_modality_does_not_count(self):
        self.value["direct"]["artifact_sha256"] = "1" * 64
        self.assertFalse(self.observe()["ready"])
        self.assertIsNone(self.observe())
        self.value["direct"]["artifact_sha256"] = self.value["artifact"]["sha256"]
        self.value["direct"]["modality"] = "performance"
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])
        self.value["direct"]["modality"] = "visual"
        self.assertEqual(self.observe()["reason"], ["first-product-sample"])

    def test_wrong_bytes_and_out_of_scope_rejected(self):
        (self.root / "sample.png").write_bytes(b"changed")
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])
        self.value["artifact"]["path"] = "../task/product-quality.json"
        self.assertEqual(self.observe()["reason"], ["invalid-evidence"])

    def test_no_manifest_or_settled_choice(self):
        self.assertIsNone(pqg.observe(self.folder, self.root, self.state))
        self.value["options"] = []
        r = self.observe()
        self.assertFalse(r["ready"])
        self.assertNotIn("select the existing authorized strong-tier", pqg.reminder(r, can_consider=True))

    def test_optional_criterion_no_new_blocker(self):
        self.value["criterion"]["required"] = False
        self.value.pop("direct")
        self.value["technical"] = self.proof(passed=True)
        r = self.observe()
        self.assertFalse(r["required"])
        self.assertIn("Continue independent work", pqg.reminder(r))
        self.assertIn("no new blocker", pqg.reminder(r))

    def test_task_evidence_path_and_bound(self):
        r = ref(self.folder, "pqg-evidence/bridge.png", b"within", "task")
        self.value["artifact"] = r
        self.value["direct"]["artifact_sha256"] = r["sha256"]
        self.value["direct"]["evidence"] = r
        self.assertEqual(self.observe()["reason"], ["first-product-sample"])

    def test_reminder_respects_available_slot_and_never_dispatches(self):
        r = self.observe()
        self.assertTrue(r["ready"])
        self.assertIn("No automatic dispatch", pqg.reminder(r, can_consider=False))
        line = pqg.reminder(r, can_consider=True, stall="weak")
        self.assertIn("do not consult twice", line)
        self.assertIn("same consultation ledger/slot", line)
        self.assertIn("text-only reviewers", line)


if __name__ == "__main__":
    unittest.main()
