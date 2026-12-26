"""Research-only grading entry point. Requires trusted, run-bound capture records."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PILOT = Path(__file__).resolve().parent
GRADER = ROOT / "2026-12-25-dory-issue-confirmation" / "grade_confirmation.py"
DORY = "9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17"
ROUTE = "http://127.0.0.1:18080/v1/chat/completions"
LUNA_ROUTE = "https://chatgpt.com/backend-api/codex/responses"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def timestamp(value):
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return t


def validate_group(manifest, group, base, now):
    ident, arm = group["case"], group["arm"]
    if ident not in manifest["cases"] or arm not in ("dory", "luna"):
        raise ValueError("unexpected case or arm")
    if group["run_id"] != manifest["run_id"]:
        raise ValueError("stale run")
    start, end = timestamp(group["started"]), timestamp(group["ended"])
    if not timestamp(manifest["started"]) <= start <= end <= timestamp(manifest["ended"]) <= now:
        raise ValueError("invalid run interval")
    files = {}
    for key in ("trace", "patch", "attestation"):
        name = group[key]["path"]
        path = (base / name).resolve()
        if not path.is_relative_to(base.resolve()) or sha(path) != group[key]["sha256"]:
            raise ValueError(key + " digest mismatch")
        files[key] = path
    att = read(files["attestation"])
    if (att["run_id"], att["case"], att["arm"], att["trace_sha256"], att["patch_sha256"]) != (
            manifest["run_id"], ident, arm, group["trace"]["sha256"], group["patch"]["sha256"]):
        raise ValueError("attestation binding mismatch")
    if not start <= timestamp(att["captured_at"]) <= end:
        raise ValueError("stale attestation")
    # Raw capture is independently hashed, and must describe this exact run and group.
    raw = (base / att["capture"]["path"]).resolve()
    if not raw.is_relative_to(base.resolve()) or sha(raw) != att["capture"]["sha256"]:
        raise ValueError("capture digest mismatch")
    capture = read(raw)
    if (capture["run_id"], capture["case"], capture["arm"]) != (manifest["run_id"], ident, arm):
        raise ValueError("capture binding mismatch")
    if not start <= timestamp(capture["captured_at"]) <= end:
        raise ValueError("stale capture")
    if arm == "dory":
        if (capture.get("sha256"), capture.get("architecture"), capture.get("loops"),
            capture.get("route")) != (DORY, "dory2", 4, ROUTE):
            raise ValueError("incorrect Dory runtime")
    elif (capture.get("served_model"), capture.get("provider"), capture.get("route")) != (
            "gpt-6-luna", "codex", LUNA_ROUTE):
        raise ValueError("incorrect Luna runtime")
    log = (base / capture["runtime_log"]["path"]).resolve()
    if not log.is_relative_to(base.resolve()) or sha(log) != capture["runtime_log"]["sha256"]:
        raise ValueError("runtime log digest mismatch")
    observed = read(log)
    if (observed["run_id"], observed["case"], observed["arm"]) != (manifest["run_id"], ident, arm):
        raise ValueError("runtime log binding mismatch")
    if not start <= timestamp(observed["captured_at"]) <= end:
        raise ValueError("stale runtime log")
    if observed["identity"] != {k: capture.get(k) for k in (
            ("sha256", "architecture", "loops", "route") if arm == "dory"
            else ("served_model", "provider", "route"))}:
        raise ValueError("runtime observation mismatch")
    if observed["receipts"] != capture["receipts"]:
        raise ValueError("runtime receipt observation mismatch")
    if arm == "dory":
        # Check original startup output and the offline GGUF guard record as well.
        evidence = observed["startup_evidence"]
        for key in ("server_log", "gguf_guard"):
            path = (base / evidence[key]["path"]).resolve()
            if not path.is_relative_to(base.resolve()) or sha(path) != evidence[key]["sha256"]:
                raise ValueError("startup evidence digest mismatch")
        logtext = (base / evidence["server_log"]["path"]).read_text(encoding="utf-8-sig")
        if not (re.search(r"general\.architecture\s+str\s*=\s*dory2\b", logtext)
                and re.search(r"dory2\.num_loops\s+\w+\s*=\s*4\b", logtext)
                and "model loaded" in logtext):
            raise ValueError("server startup identity mismatch")
        guard = read(base / evidence["gguf_guard"]["path"])
        if guard["sha256"] != DORY or guard["metadata"].get("general.architecture") != "dory2" or guard["metadata"].get("dory2.num_loops") != 4:
            raise ValueError("GGUF guard mismatch")
    rows = [json.loads(s) for s in files["trace"].read_text(encoding="utf8").splitlines()]
    receipts = capture["receipts"]
    if not 1 <= len(rows) <= 24 or len(receipts) != len(rows):
        raise ValueError("invalid call count")
    for step, (row, receipt) in enumerate(zip(rows, receipts)):
        if (row["id"], row["arm"], row["step"]) != (ident, arm, step):
            raise ValueError("trace binding mismatch")
        if (receipt["run_id"], receipt["case"], receipt["arm"], receipt["route"]) != (
                manifest["run_id"], ident, arm, ROUTE if arm == "dory" else LUNA_ROUTE):
            raise ValueError("receipt binding mismatch")
        if row["status"] != "completed" or row["receipt"]["dispatch_count"] != 1 or row["receipt"]["synthetic"] is not False:
            raise ValueError("unverified dispatch")
        if row["receipt"]["served_model"] != ("dory2:bf16" if arm == "dory" else "gpt-6-luna"):
            raise ValueError("served model mismatch")
        if receipt["packet_sha256"] != row["packet_sha256"]:
            raise ValueError("receipt packet mismatch")
        if not start <= timestamp(receipt["captured_at"]) <= end:
            raise ValueError("stale receipt")
        expected = DORY if arm == "dory" else "gpt-6-luna"
        if receipt["model"] != expected:
            raise ValueError("receipt model mismatch")
    return files["patch"]


def validate_bundle(manifest, base, now):
    if manifest["cases"] != read(PILOT / "protocol.json")["eligible"]:
        raise ValueError("frozen cases changed")
    protocol = read(PILOT / "protocol.json")
    for name, expected_hash in protocol["files"].items():
        if sha(PILOT / name) != expected_hash:
            raise ValueError("frozen source changed")
    if manifest["prompts_sha256"] != protocol["prompts_sha256"] or sha(base / "prompts.json") != protocol["prompts_sha256"]:
        raise ValueError("prompt digest mismatch")
    if [p["instance_id"] for p in read(base / "prompts.json")] != manifest["cases"]:
        raise ValueError("prompt cases mismatch")
    if protocol["limits"]["calls"] != 24:
        raise ValueError("frozen budget mismatch")
    if manifest["protocol_sha256"] != sha(PILOT / "protocol.json"):
        raise ValueError("protocol mismatch")
    if manifest["calls_per_arm"] != 24 or not manifest["run_id"]:
        raise ValueError("invalid run limits")
    expected = {(i, a) for i in manifest["cases"] for a in ("dory", "luna")}
    groups = manifest["groups"]
    if len(groups) != len(expected) or {(g["case"], g["arm"]) for g in groups} != expected:
        raise ValueError("incomplete or duplicate groups")
    return {(g["case"], g["arm"]): validate_group(manifest, g, base, now) for g in groups}


def guarded_grade(manifest_path, predictions, grader_args, invoke=subprocess.run):
    manifest = read(manifest_path)
    patches = validate_bundle(manifest, manifest_path.parent, datetime.now(timezone.utc))
    if set(predictions) != {"dory", "luna"}:
        raise ValueError("missing prediction arm")
    for arm, path in predictions.items():
        rows = [json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]
        if [r["instance_id"] for r in rows] != manifest["cases"]:
            raise ValueError("prediction selection mismatch")
        for row in rows:
            if row["model_name_or_path"] != arm or row["model_patch"].encode() != patches[(row["instance_id"], arm)].read_bytes():
                raise ValueError("prediction patch mismatch")
    dataset = (manifest_path.parent / manifest["dataset"]["path"]).resolve()
    if not dataset.is_relative_to(manifest_path.parent.resolve()) or sha(dataset) != manifest["dataset"]["sha256"]:
        raise ValueError("dataset digest mismatch")
    if grader_args:
        raise ValueError("unapproved grader arguments")
    env = dict(os.environ, AMP_SWE_IMAGES=str(PILOT / "images.json"))
    # Both arms use the same pinned image map and dataset.
    for arm in ("dory", "luna"):
        invoke([sys.executable, str(GRADER), "--predictions_path", str(predictions[arm]),
                "--run_id", manifest["run_id"] + "-" + arm, "--dataset_name", str(dataset),
                "--split", "test", "--max_workers", "1"], check=True, env=env)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--dory-predictions", type=Path, required=True)
    p.add_argument("--luna-predictions", type=Path, required=True)
    p.add_argument("--execute-grading", action="store_true")
    a = p.parse_args()
    if not a.execute_grading:
        p.error("grading requires explicit authorization and --execute-grading")
    guarded_grade(a.manifest, {"dory": a.dory_predictions, "luna": a.luna_predictions}, [])


if __name__ == "__main__":
    main()







