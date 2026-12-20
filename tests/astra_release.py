"""Offline controls for the private release workflow."""
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/amp/scripts"))
import astra_release as ar


def fixture(folder, name, packet, allow):
    rid = name
    choice = dict(type="selection", option_id="0", why=json.dumps(dict(
        rationale=["Pair status and reference"], requirements=["Keep both visible"],
        prohibitions=["No color alone"], acceptance=["Visible at 1280px"], uncertainty=[])))
    if name.startswith("review"):
        if allow:
            (folder / (name + ".once")).touch(exist_ok=False)
        return dict(option_id="approve"), rid
    response = dict(schema_version=1, operation="decide", status="completed", contribution=choice,
                    receipt_write_failed=False, receipt_id=rid, receipt=dict(receipt_id=rid,
                    outcome="completed", dispatch_count=1, synthetic=False, provider="codex",
                    profile=dict(model=ar.MODEL), served_model=ar.MODEL))
    if allow:
        (folder / (name + ".response.json")).write_bytes(ar.encode(response))
        (folder / (name + ".once")).touch()
    return choice, rid


def scenario(change, count=1):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "run"
        plan = [dict(brief="Find held item", constraints=["Use Held"], initial="1",
                     texts=["Held B-321", "B-321"]) for _ in range(count)]
        ar.release(plan, folder, "prepare")
        assert not (folder / "released.json").exists()
        (folder / "inspection").write_bytes(b"fixture")
        for index in range(count):
            path = folder / f"{index}.proof.json"
            proof = json.loads(path.read_bytes())
            for row in proof["checks"].values():
                row.update(status="VERIFIED", reviewer="inspector", location="row 1",
                           observation="visible", path="inspection", sha256=ar.digest(b"fixture"))
            checks = proof["checks"]
            if change == "missing":
                del checks["requirements-0"]
            if change == "rationale":
                checks["rationale-0"]["source"] = "Prefer aesthetics"
            if change == "pending":
                checks["acceptance-0"]["status"] = "IMPLEMENTED"
            path.write_bytes(ar.encode(proof))
        artifact = folder / "0.artifact"
        if change == "rewrite":
            artifact.write_bytes(b"Different")
        if change == "missing artifact":
            artifact.unlink()
        if change == "memory":
            (folder / "0.response.json").unlink()
        if change == "lost evidence":
            (folder / "inspection").unlink()
        ar.release(plan, folder, "finish")
        if change == "tamper":
            (folder / "released.json").write_bytes(b"[]")
        ar.release(plan, folder, "verify")


with patch.dict(os.environ, CI=""), patch.object(ar, "call", fixture):
    for n in (1, 2, 3, 5, 12):
        scenario(None, n)
    for case in ("missing", "rationale", "pending", "rewrite", "missing artifact",
                 "memory", "lost evidence", "tamper"):
        try:
            scenario(case)
        except (ValueError, FileNotFoundError):
            continue
        raise AssertionError(case)
print("8 negative controls blocked, 5 positives cleared. Offline fixtures only.")
