"""Evidence-triggered Product Quality Gate (PQG); local routing, never dispatch.

A producer records a compact, task-local observation when a product checkpoint
actually occurs. File identity checks are not proof of semantic quality, and a
manifest cannot grant permission or establish that a reviewer saw its evidence.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile

MANIFEST = "product-quality.json"
MAX_MANIFEST_BYTES = 32768
MAX_PROOF_BYTES = 16 * 1024 * 1024
MAX_CRITERIA = 32
MAX_TRIGGERS = 128
HEX = re.compile(r"[0-9a-f]{64}")
IDENT = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}")


def _object(value):
    if not isinstance(value, dict):
        raise ValueError("object required")
    return value


def _text(value, limit=600):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("bounded text required")
    return value


def _number(value):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < 0):
        raise ValueError("nonnegative number required")
    return value


def _hash(value):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError("sha256 required")
    return value


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _read_bounded(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit+1)
    if len(data) > limit:
        raise ValueError("evidence exceeds bound")
    return data


def _reference(value, root, folder):
    """Only task-local or project-local regular files; don't follow out-of-scope links."""
    value = _object(value)
    if set(value) != {"scope", "path", "sha256"}:
        raise ValueError("reference requires scope, relative path, sha256")
    scope = value["scope"]
    base = {"project": root, "task": folder}.get(scope)
    if base is None:
        raise ValueError("unknown evidence scope")
    base = Path(base).resolve()
    rel = Path(_text(value["path"], 1000))
    if rel.is_absolute() or rel.drive or ".." in rel.parts:
        raise ValueError("evidence path must stay in scope")
    path = (base / rel).resolve(strict=True)
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError("evidence must be a scoped regular file")
    # Task scope is for copied original evidence, not agent notes or receipts.
    if scope == "task" and (not path.relative_to(base).parts or path.relative_to(base).parts[0] != "pqg-evidence"):
        raise ValueError("task evidence must be under pqg-evidence")
    if scope == "project" and any(part.startswith(".") for part in path.relative_to(base).parts):
        raise ValueError("internal paths are not product evidence")
    if path.stat().st_size > MAX_PROOF_BYTES:
        raise ValueError("evidence exceeds bound")
    digest = hashlib.sha256(_read_bounded(path, MAX_PROOF_BYTES)).hexdigest()
    if digest != _hash(value["sha256"]):
        raise ValueError("evidence identity mismatch")
    return digest


def _proof(value, root, folder, artifact):
    if value is None:
        return None
    value = _object(value)
    if _hash(value.get("artifact_sha256")) != artifact:
        raise ValueError("proof does not match artifact")
    return _reference(value.get("evidence"), root, folder)


def _direct(value, root, folder, artifact):
    if value is None:
        return None
    digest = _proof(value, root, folder, artifact)
    modality = value.get("modality")
    if modality not in {"visual", "audio", "interaction", "user", "performance"}:
        raise ValueError("unsupported direct evidence modality")
    if value.get("result") not in {"pass", "below_target", "unknown"}:
        raise ValueError("direct observation result required")
    change = value.get("change", "unknown")
    if change not in {"improved", "unchanged", "worse", "unknown"}:
        raise ValueError("invalid comparison")
    comparison = value.get("comparison_sha256")
    if comparison is not None:
        comparison = _hash(comparison)
        if comparison == artifact:
            raise ValueError("comparison must identify a different artifact")
    if change != "unknown" and comparison is None:
        raise ValueError("change requires a comparison artifact")
    return {"digest": digest, "modality": modality, "result": value["result"],
            "change": change, "comparison": comparison}


def _plan(value, root, folder, artifact):
    if value is None:
        return None
    digest = _proof(value, root, folder, artifact)
    if value.get("operation") not in {"scale", "integration", "release", "expensive_rework"}:
        raise ValueError("invalid planned checkpoint")
    estimated = _number(value.get("estimated_seconds"))
    threshold = _number(value.get("threshold_seconds"))
    if threshold == 0:
        raise ValueError("positive time threshold required")
    return {"digest": digest, "operation": value["operation"],
            "high_cost": estimated >= threshold, "estimated_seconds": estimated,
            "threshold_seconds": threshold}


def inspect(manifest, root, folder):
    """Validate actual bounded bytes, scope, and per-version observation identities."""
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("task-local manifest required")
    return inspect_value(json.loads(_read_bounded(manifest, MAX_MANIFEST_BYTES)), root, folder)


def inspect_value(value, root, folder):
    value = _object(value)
    if value.get("version") != 1 or type(value.get("version")) is not int:
        raise ValueError("PQG manifest version 1 required")
    criterion = _object(value.get("criterion"))
    cid = criterion.get("id")
    if not isinstance(cid, str) or not IDENT.fullmatch(cid):
        raise ValueError("stable criterion id required")
    target = _text(criterion.get("target"))
    required = criterion.get("required")
    if type(required) is not bool:
        raise ValueError("criterion required flag must be explicit")
    if not isinstance(criterion.get("modality"), str) or criterion["modality"] not in {
            "visual", "audio", "interaction", "user", "performance"}:
        raise ValueError("criterion requires an appropriate direct modality")
    artifact = _reference(value.get("artifact"), root, folder)
    direct = _direct(value.get("direct"), root, folder, artifact)
    # A valid performance trace cannot discharge a visual or interaction criterion.
    if direct is not None and direct["modality"] != criterion["modality"]:
        raise ValueError("direct evidence modality must match the product criterion")
    technical = value.get("technical")
    if technical is not None:
        technical_digest = _proof(technical, root, folder, artifact)
        technical = {"digest": technical_digest, "passed": technical.get("passed")}
        if type(technical["passed"]) is not bool:
            raise ValueError("technical pass must be explicit")
    baseline = value.get("baseline")
    baseline_digest = _reference(baseline, root, folder) if baseline is not None else None
    plan = _plan(value.get("planned"), root, folder, artifact)
    options = value.get("options", [])
    if not isinstance(options, list) or len(options) > 4:
        raise ValueError("supply up to four material alternatives")
    options = [_text(option, 300) for option in options]
    meaningful_options = len({option.strip().casefold() for option in options}) >= 2
    # A changed target/ref is a material decision; changing prose elsewhere isn't.
    definition = _digest([cid, target, required, criterion["modality"], baseline_digest])
    return {"criterion": cid, "definition": definition, "required": required,
            "artifact": artifact, "direct": direct, "technical": technical, "plan": plan,
            "alternatives": meaningful_options, "baseline": baseline_digest}


def evaluate(observation, state):
    """Return one local event record for new, materially distinct checkpoints."""
    criteria = state.setdefault("pqg_criteria", {})
    handled = state.setdefault("pqg_emitted", [])
    if not isinstance(criteria, dict) or not isinstance(handled, list):
        raise ValueError("invalid PQG state")
    key = observation["definition"]
    if key not in criteria and len(criteria) >= MAX_CRITERIA:
        raise ValueError("PQG criterion bound reached")
    history = criteria.setdefault(key, {})
    artifact = observation["artifact"]
    direct = observation["direct"]
    technical = observation["technical"]
    plan = observation["plan"]
    reasons = {}
    if direct is not None and not history.get("first_sample"):
        history["first_sample"] = artifact
        reasons["first-product-sample"] = artifact
    if direct is not None and artifact != history.get("last_direct"):
        if (direct["result"] == "below_target" and direct["change"] in {"unchanged", "worse"}
                and direct["comparison"] == history.get("last_direct")):
            history["stagnant"] = int(history.get("stagnant", 0)) + 1
        else:
            history["stagnant"] = 0
        history["last_direct"] = artifact
    if history.get("stagnant", 0) >= 2 and direct is not None and direct["result"] == "below_target":
        reasons["quality-stagnation"] = artifact
        history["stagnant"] = 0
    if technical and technical["passed"] and (direct is None or direct["result"] == "unknown"):
        reasons["technical-pass-without-product-evidence"] = artifact
    if plan and plan["high_cost"]:
        # Same artifact/operation is one decision regardless of trivial estimate churn.
        reasons["high-cost-checkpoint"] = _digest([artifact, plan["operation"]])
    new = {reason: _digest([key, reason, identity]) for reason, identity in reasons.items()
           if _digest([key, reason, identity]) not in handled}
    if not new:
        return None
    if len(handled) + len(new) > MAX_TRIGGERS:
        raise ValueError("PQG trigger bound reached")
    handled.extend(new.values())
    # Unknown evidence or alternatives cannot justify a model call. Local proof
    # gathering remains useful; neither path is a release acceptance.
    direct_ready = direct is not None and direct["result"] != "unknown"
    plan_only = bool(not direct_ready and plan and plan["high_cost"] and observation["baseline"])
    ready = bool((direct_ready or plan_only) and observation["alternatives"])
    return {"reason": sorted(new), "candidate": _digest(sorted(new.values())),
            "ready": ready, "plan_only": plan_only, "required": observation["required"]}


def observe(folder, root, state):
    manifest = Path(folder) / MANIFEST
    if not manifest.exists() and not manifest.is_symlink():
        return None
    try:
        observation = inspect(manifest, root, folder)
        state.pop("pqg_invalid", None)
        return evaluate(observation, state)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError, OverflowError):
        # Invalid evidence is not a reason to spend or stop otherwise useful work.
        # Deduplicate malformed-input reminders by bounded manifest identity.
        try:
            digest = hashlib.sha256(_read_bounded(manifest, MAX_MANIFEST_BYTES)).hexdigest() if not manifest.is_symlink() else "invalid"
        except (OSError, ValueError):
            digest = "invalid"
        if state.get("pqg_invalid") == digest:
            return None
        state["pqg_invalid"] = digest
        return {"reason": ["invalid-evidence"], "candidate": "invalid", "ready": False,
                "required": None}


def reminder(candidate, *, can_consider=False, stall=None):
    reasons = ", ".join(candidate["reason"])
    prefix = "AMP Product Quality Gate: " + reasons + ". "
    if stall:
        prefix += ("Coalesce the existing " + stall + " signal into this same decision; do not consult twice. "
                   "Run the smallest discriminating recovery check as well. ")
    if candidate["required"] is True:
        prefix += "A required criterion stays unverified until the exact-version evidence establishes acceptance. "
    if not candidate["ready"]:
        return prefix + ("Check the current artifact, direct product evidence and materially different options locally. "
                         "Do not infer quality from technical tests or missing media. If the choice is settled, record why and move on. Continue independent work. "
                         "No model dispatch, no new blocker.")
    if not can_consider:
        return prefix + ("No automatic dispatch; local review and independent work remain available. "
                         "Respect existing authorization and reconcile shared consultation allowance/receipts. "
                         "Do not accept an unverified required criterion.")
    if candidate.get("plan_only"):
        prefix += "Review the proposed route only; direct product experience is unknown and cannot be certified. "
    return prefix + ("Review the original artifact, baseline and applicable quality criterion independently. "
                     "If a material question survives local checks, select the existing authorized strong-tier ask "
                     "and same consultation ledger/slot. Attach only authorized actual evidence; text-only reviewers "
                     "cannot claim to see/hear/play. Ask for the biggest gap, highest-value reversible next action, "
                     "acceptance criterion and a falsifier. Write the decision, receipt and outcome in SCRATCH.md; "
                     "verify against the exact artifact and carry unresolved required criteria forward. No automatic dispatch.")


def record(value, scratch, root):
    """Validate an explicit producer checkpoint and atomically publish locally."""
    scratch = Path(scratch).resolve(strict=True)
    root = Path(root).resolve(strict=True)
    if scratch.name != "SCRATCH.md" or not scratch.is_file() or not root.is_dir():
        raise ValueError("existing task scratch and project root required")
    folder = scratch.parent
    manifest = folder / MANIFEST
    if manifest.is_symlink():
        raise ValueError("manifest must not be a symlink")
    output = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()
    if len(output) > MAX_MANIFEST_BYTES:
        raise ValueError("manifest exceeds bound")
    inspect_value(value, root, folder)
    with tempfile.NamedTemporaryFile(dir=folder, prefix=".pqg-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(output)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(manifest)
    finally:
        temporary.unlink(missing_ok=True)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("record",))
    parser.add_argument("--scratch", required=True, type=Path)
    parser.add_argument("--project-root", required=True, type=Path)
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(MAX_MANIFEST_BYTES+1)
        if len(raw) > MAX_MANIFEST_BYTES:
            raise ValueError("manifest exceeds bound")
        record(json.loads(raw), args.scratch, args.project_root)
    except (OSError, TypeError, ValueError, KeyError, RuntimeError, OverflowError):
        print(json.dumps({"recorded": False, "reason": "invalid-or-unavailable-evidence", "dispatch": False}))
        return 2
    print(json.dumps({"recorded": True, "dispatch": False, "acceptance": "unverified"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
