"""Offline preflight for a future matched Dory run. No dispatch or grading."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "2026-12-25-dory-gpu-attested"
OFFICIAL = "9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17"
CASES = ["pytest-dev__pytest-5840", "sympy__sympy-21847", "sphinx-doc__sphinx-7748"]


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_manifest(protocol, selection, prompts):
    if protocol["selected"] != CASES or protocol["eligible"] != CASES:
        raise ValueError("selection mismatch")
    if selection["selected"] != CASES or [p["instance_id"] for p in prompts] != CASES:
        raise ValueError("prompt selection mismatch")
    if protocol["limits"]["calls"] != 24 or protocol["limits"]["timeout_ms"] != 120000:
        raise ValueError("budget mismatch")
    if not all(protocol["controls"][i]["passed"] is True for i in CASES):
        raise ValueError("gold control missing")
    if set(protocol["images"]) != set(CASES):
        raise ValueError("image mismatch")


def check_identity(identity):
    # This checks supplied evidence only. A live runner must independently attest it.
    if (identity.get("sha256") != OFFICIAL or
            identity.get("architecture") != "dory2" or
            identity.get("configured_loops") != 4):
        raise ValueError("runtime identity mismatch")


def check_before_grading(protocol, selection, prompts, identity):
    check_manifest(protocol, selection, prompts)
    check_identity(identity)


def inspect(private):
    protocol = json.loads((OLD / "protocol.json").read_text(encoding="utf8"))
    for name, expected in protocol["files"].items():
        if digest(OLD / name) != expected:
            raise ValueError("source mismatch: " + name)
    if digest(private / "prompts.json") != protocol["prompts_sha256"]:
        raise ValueError("prompt digest mismatch")
    selection = json.loads((OLD / "selection.json").read_text(encoding="utf8"))
    prompts = json.loads((private / "prompts.json").read_text(encoding="utf8"))
    check_manifest(protocol, selection, prompts)
    historical = {"sha256": protocol["runtime"]["gguf_sha256"],
                  "architecture": "qwen3", "configured_loops": None}
    try:
        check_before_grading(protocol, selection, prompts, historical)
    except ValueError as e:
        rejection = str(e)
    else:
        raise AssertionError("historical wrong model passed")
    # Synthetic positive control checks logic, never a runtime attestation.
    check_before_grading(protocol, selection, prompts,
                         {"sha256": OFFICIAL, "architecture": "dory2", "configured_loops": 4})
    return {"mode": "offline_only", "cases": CASES, "arms": ["dory", "luna"],
            "calls_per_arm_per_case": 24, "timeout_ms_per_call": 120000,
            "manifest_sources_verified": len(protocol["files"]),
            "prompt_digest_verified": True, "gold_controls_recorded": 3,
            "grading_rules": "same pinned SWE-bench official harness and image per case",
            "historical_wrong_model_rejected": rejection,
            "synthetic_positive_control": True, "runtime_attested": False,
            "dispatches": 0, "grades_started": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_manifest_directory", type=Path)
    print(json.dumps(inspect(parser.parse_args().private_manifest_directory), indent=2))

