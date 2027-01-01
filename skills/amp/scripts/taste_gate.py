"""Offline prototype for the taste-transfer study's binding choice gate.

This checks a record's shape and documented disposition. It does not judge whether
an override is true; an independent reviewer must attest to the evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


ALLOWED_OVERRIDES = {
    "user_instruction",
    "factual_conflict",
    "safety_accessibility",
    "infeasible_option",
    "audience_conflict",
}


def obligations(choice, constraints):
    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError("duplicate directive field")
        return dict(pairs)

    directive = json.loads(choice["why"], object_pairs_hook=unique)
    keys = ("rationale", "requirements", "prohibitions", "acceptance", "uncertainty")
    if set(directive) != set(keys) or directive["uncertainty"] != []:
        raise ValueError("missing or uncertain directive")
    checks = {}
    for key in (*keys[:-1], "constraints"):
        values = constraints if key == "constraints" else directive[key]
        if not isinstance(values, list) or (not values and key not in ("constraints", "prohibitions")):
            raise ValueError("invalid " + key)
        for i, value in enumerate(values):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("blank obligation")
            checks[f"{key}-{i}"] = value
    return checks


def verify_proof(root, checks, proof, digest, response_hash):
    if (proof["artifact_sha256"] != digest or proof["response_sha256"] != response_hash
            or set(proof["checks"]) != set(checks)):
        raise ValueError("stale or missing evidence")
    for key, original in checks.items():
        row = proof["checks"][key]
        if (row["source"] != original or row["status"] != "VERIFIED"
                or not all(isinstance(row[field], str) and row[field].strip()
                           for field in ("location", "observation", "reviewer"))
                or row["reviewer"].strip().lower() == "luna"):
            raise ValueError("unverified " + key)
        path, error = checked_file(root, row["path"], row["sha256"])
        if error or not path.is_file() or not path.stat().st_size:
            raise ValueError("missing evidence for " + key)


def evaluate(record: dict[str, Any], *, base_dir: Path | None = None) -> dict[str, str]:
    """Return a stable status and reason for one binding taste decision."""
    required = {"schema_version", "options", "astra_choice", "luna_initial_choice", "final_choice", "astra_evidence", "artifact"}
    missing = sorted(required - record.keys())
    if missing:
        return {"status": "invalid", "reason": "missing:" + ",".join(missing)}
    if record["schema_version"] not in (1, 2):
        return {"status": "invalid", "reason": "unsupported_schema"}
    root = (base_dir or Path.cwd()).resolve()
    options = record["options"]
    if not isinstance(options, list) or not options or any(not isinstance(x, str) or not x for x in options):
        return {"status": "invalid", "reason": "invalid_options"}
    if len(options) != len(set(options)):
        return {"status": "invalid", "reason": "duplicate_options"}
    for field in ("astra_choice", "luna_initial_choice", "final_choice"):
        if record[field] not in options:
            return {"status": "invalid", "reason": field + "_not_in_options"}

    astra_evidence = record["astra_evidence"]
    if not isinstance(astra_evidence, dict) or set(astra_evidence) != {"path", "sha256"} or not all(isinstance(astra_evidence[key], str) for key in astra_evidence):
        return {"status": "invalid", "reason": "invalid_astra_evidence_record"}
    response_path, response_error = checked_file(root, astra_evidence["path"], astra_evidence["sha256"])
    if response_error:
        return {"status": "invalid", "reason": "astra_" + response_error}
    try:
        response = json.loads(response_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"status": "invalid", "reason": "astra_response_unavailable_or_invalid_json"}
    if not isinstance(response, dict) or response.get("schema_version") != 1 or response.get("operation") != "decide":
        return {"status": "invalid", "reason": "astra_response_not_decision_v1"}
    receipt = response.get("receipt")
    contribution = response.get("contribution")
    if response.get("status") != "completed" or not isinstance(contribution, dict) or contribution.get("type") != "selection":
        return {"status": "invalid", "reason": "astra_response_not_completed_selection"}
    if contribution.get("option_id") != record["astra_choice"]:
        return {"status": "invalid", "reason": "astra_response_choice_mismatch"}
    receipt_id = response.get("receipt_id")
    if not isinstance(receipt_id, str) or not isinstance(receipt, dict) or receipt.get("receipt_id") != receipt_id:
        return {"status": "invalid", "reason": "astra_receipt_identity_mismatch"}
    model = receipt.get("served_model")
    if receipt.get("outcome") != "completed" or receipt.get("dispatch_count") != 1 or receipt.get("synthetic") is not False:
        return {"status": "invalid", "reason": "astra_receipt_not_live_single_completion"}
    if not isinstance(model, str) or not model.endswith("-astra"):
        return {"status": "invalid", "reason": "astra_receipt_model_mismatch"}

    artifact = record["artifact"]
    if not isinstance(artifact, dict) or not all(isinstance(artifact.get(k), str) for k in ("path", "sha256", "choice")):
        return {"status": "invalid", "reason": "invalid_artifact_record"}
    if artifact["choice"] not in options or artifact["choice"] != record["final_choice"]:
        return {"status": "invalid", "reason": "artifact_choice_mismatch"}
    digest = artifact["sha256"].lower()
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        return {"status": "invalid", "reason": "invalid_artifact_sha256"}
    resolved, artifact_error = checked_file(root, artifact["path"], digest)
    if artifact_error:
        return {"status": "invalid", "reason": "artifact_" + artifact_error}

    if record["schema_version"] == 2:
        try:
            if (model != "gpt-6.3-astra" or receipt["provider"] not in {"codex", "openai-api", "openrouter", "openai-compatible"}
                    or receipt["profile"]["model"] != model or response["receipt_write_failed"] is not False
                    or record["final_choice"] != record["astra_choice"] or not resolved.stat().st_size):
                raise ValueError("untrusted or deviating decision")
            verify_proof(root, obligations(contribution, record["constraints"]), record["proof"],
                         digest, astra_evidence["sha256"])
        except (KeyError, TypeError, AttributeError, ValueError, OSError):
            return {"status": "invalid", "reason": "unverified_requirements"}

    override = record.get("override")
    if record["final_choice"] == record["astra_choice"]:
        if override is not None:
            return {"status": "invalid", "reason": "override_without_disagreement"}
        return {"status": "pass", "reason": "astra_choice_followed"}

    if not isinstance(override, dict):
        return {"status": "fail", "reason": "astra_choice_not_followed"}
    reason = override.get("reason")
    if reason not in ALLOWED_OVERRIDES:
        return {"status": "fail", "reason": "unrecognized_override"}
    evidence = override.get("evidence")
    if not isinstance(evidence, list) or not evidence or any(not isinstance(x, str) or not x.strip() for x in evidence):
        return {"status": "fail", "reason": "override_evidence_missing"}
    if reason == "audience_conflict":
        return {"status": "fail", "reason": "audience_evidence_does_not_override_astra"}

    review = override.get("review")
    if not isinstance(review, dict) or review.get("status") != "approved" or not review.get("reviewer"):
        return {"status": "review_required", "reason": "override_needs_independent_approval"}
    return {"status": "pass", "reason": "reviewed_override:" + reason}


def checked_file(root: Path, relative_path: str, digest: str) -> tuple[Path | None, str | None]:
    """Check that a referenced file is contained and its bytes match the record."""
    if Path(relative_path).is_absolute():
        return None, "path_must_be_relative"
    if len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest.lower()):
        return None, "invalid_sha256"
    try:
        resolved = (root / relative_path).resolve(strict=True)
        if not resolved.is_relative_to(root):
            return None, "path_escapes_record_directory"
        actual = hashlib.sha256(resolved.read_bytes()).hexdigest()
    except (OSError, RuntimeError):
        return None, "unavailable"
    if actual != digest.lower():
        return None, "hash_mismatch"
    return resolved, None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="UTF-8 JSON decision record")
    args = parser.parse_args(argv)
    try:
        record = json.loads(args.record.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        result = {"status": "invalid", "reason": "record_read_error:" + type(error).__name__}
        print(json.dumps(result, sort_keys=True))
        return 2
    if not isinstance(record, dict):
        result = {"status": "invalid", "reason": "record_must_be_object"}
    else:
        result = evaluate(record, base_dir=args.record.resolve().parent)
    print(json.dumps(result, sort_keys=True))
    return {"pass": 0, "fail": 1, "invalid": 2}.get(result["status"], 3)


if __name__ == "__main__":
    sys.exit(main())
