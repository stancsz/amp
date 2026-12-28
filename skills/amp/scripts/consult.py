"""Offline stuck check and single reviewed tiered ask. Never retries a run."""
import argparse
import json
from pathlib import Path
import re
import os
import shutil
import subprocess
import sys
import time

MODEL = "gpt-6.2-sol"


def context_issues(packet):
    """Check diagnostic structure locally. Semantic truth still needs review."""
    if (not isinstance(packet, dict) or type(packet.get("schema_version")) is not int
            or packet.get("schema_version") != 1 or packet.get("operation") != "ask"):
        return ["invalid_packet"]
    if set(packet) - {"schema_version", "operation", "goal", "evidence", "constraints", "payload"} or packet.get("payload") != {}:
        return ["invalid_packet"]

    def words(text):
        return tuple(re.findall(r"[^\W_]+", text.lower()))

    def meaningful(text):
        if not isinstance(text, str):
            return False
        normalized = " ".join(words(text))
        return bool(normalized) and normalized not in {
            "todo", "tbd", "placeholder", "unknown", "none", "n a", "no evidence yet",
        }

    labels = ("objective", "proposed approach", "unresolved question")
    fields = {}
    issues = []
    goal = packet.get("goal")
    if not isinstance(goal, str):
        return ["invalid_goal"]
    for line in goal.splitlines():
        if not line.strip():
            continue
        label, separator, value = line.partition(":")
        label = label.strip().lower()
        if not separator or label not in labels or label in fields:
            issues.append("invalid_goal_fields")
            continue
        fields[label] = value.strip()
        if not meaningful(value):
            issues.append("invalid_" + label.replace(" ", "_"))
    for label in labels:
        if label not in fields:
            issues.append("missing_" + label.replace(" ", "_"))
    values = [words(fields[label]) for label in labels if label in fields]
    if len(set(values)) != len(values):
        issues.append("repeated_goal")
    seen = set(values) | {words(goal)}
    for key in ("evidence", "constraints"):
        entries = packet.get(key)
        if not isinstance(entries, list) or not entries or not all(meaningful(v) for v in entries):
            issues.append("invalid_" + key)
        if isinstance(entries, list):
            for value in entries:
                if isinstance(value, str):
                    normalized = words(value)
                    if normalized in seen:
                        issues.append("repeated_" + key)
                    seen.add(normalized)
    return sorted(set(issues))


def triggers(failures, minutes, symptoms, negligible, replacement):
    reasons = []
    if failures >= 2:
        reasons.append("repeated failure")
    if minutes >= 15:
        reasons.append("stalled debugging")
    if symptoms >= 2:
        reasons.append("replacement architecture" if replacement else "shared cause")
    if negligible:
        reasons.append("negligible improvement")
    return reasons


def invoke(args, data=None):
    return subprocess.run(["amp", *args], input=data, stdout=subprocess.PIPE)


def check_receipt(result, receipt, marker, code, model=MODEL, provider="codex", effort="medium"):
    if (result.get("receipt") != receipt or not receipt.get("receipt_id")
            or result.get("receipt_id") != receipt["receipt_id"]
            or result.get("receipt_write_failed") is not False
            or result.get("operation") != "ask" or receipt.get("operation") != "ask"
            or receipt.get("synthetic") is not False
            or type(receipt.get("dispatch_count")) is not int):
        return "unknown"
    if marker.exists() and (not marker.is_file() or
                            marker.read_text().strip() != receipt["receipt_id"]):
        return "unknown"
    count = receipt["dispatch_count"]
    if (result.get("status") == receipt.get("outcome") == "rejected"
            and result.get("code") == "review_mismatch" and count == 0
            and receipt.get("provider") is None and receipt.get("served_model") is None
            and not marker.exists()):
        return "inspect-and-revalidate"
    answer = result.get("contribution") or {}
    profile = receipt.get("profile") or {}
    if (code == 2 and marker.is_file() and count == 1
            and result.get("status") == receipt.get("outcome") == "insufficient"
            and result.get("code") is None and not answer
            and receipt.get("provider") == provider and profile.get("effort") == effort
            and receipt.get("served_model") == profile.get("model") == model):
        return "insufficient"
    if (code == 0 and marker.is_file() and count == 1
            and result.get("status") == receipt.get("outcome") == "completed"
            and receipt.get("provider") == provider
            and receipt["profile"]["effort"] == effort
            and receipt.get("served_model") == receipt["profile"]["model"] == model
            and answer.get("type") == "insight" and isinstance(answer.get("text"), str)
            and answer["text"].strip()):
        return "advice-pending-verification"
    return "spent" if count == 1 and marker.is_file() else "unknown"


def consult(packet, marker, attachments, journal, run=invoke, tier="routine", pqg=None):
    if marker.with_name("consultation.once").exists() and marker.name == "consultation.01.once":
        raise ValueError("legacy intent occupies first slot")
    if marker.exists() or not marker.with_name("SCRATCH.md").is_file():
        raise ValueError("check scratch and existing intent before dispatch")
    issues = context_issues(json.loads(packet))
    if issues:
        return dict(state="insufficient", code="insufficient_context", tier=tier,
                    dispatch_count=0, served_model=None, receipt_file=None, issues=issues)
    if json.loads(packet)["operation"] != "ask":
        raise ValueError("diagnostic ask required")
    staged = None
    if pqg is not None:
        import product_quality
        product_quality.validate_question(pqg["candidate"],pqg["scratch"],pqg["root"],packet)
        staged = product_quality.stage_consultation(pqg["candidate"], pqg["scratch"], pqg["root"],
                                                    pqg["slot"], attachments, tier)
        attachments = staged["attachments"]
    config = run(["config", "resolve", "--operation", "ask", "--tier", tier])
    if config.returncode:
        raise ValueError("tier configuration rejected")
    resolved = json.loads(config.stdout)
    if not resolved.get("provider_enabled", True):
        return dict(state="unavailable", code="provider_disabled_in_build", tier=tier,
                    dispatch_count=0, served_model=None, receipt_file=None)
    provider, model, effort = resolved["provider"], resolved["model"], resolved["effort"]
    if provider not in ("codex", "openrouter", "openai-compatible"):
        raise ValueError("unsupported tier provider")
    if provider != "codex" and attachments:
        raise ValueError("external tiers are text only")
    profile = ["--request", "-", "--tier", tier, "--model", model, "--effort", effort,
               "--timeout-ms", "120000", "--context", "4096", "--prompt-tokens", "2000", "--answer", "600"]
    exact_profile = None
    if pqg is not None:
        exact = run(["config","resolve","--operation","ask",*profile[2:]])
        if exact.returncode:
            raise ValueError("cannot resolve exact PQG profile")
        exact_profile = json.loads(exact.stdout)
        if (exact_profile.get("provider"), exact_profile.get("model"), exact_profile.get("effort")) != (provider, model, effort):
            raise ValueError("PQG route changed during validation")
        product_quality.verify_staged(staged)
    for path in attachments:
        profile.extend(["--attach", path])
    validated = run(["validate", "--review", *profile], packet)
    review = json.loads(validated.stdout)
    digest = review.get("review_sha256", "")
    if (validated.returncode or review.get("valid") is not True
            or review.get("model") != model or review.get("operation") != "ask"
            or not re.fullmatch("[0-9a-f]{64}", digest)):
        raise ValueError("invalid local review; no run attempted")
    if pqg is not None:
        product_quality.prepare_consultation(pqg["candidate"], pqg["scratch"], pqg["root"], pqg["slot"],
                                             packet, staged=staged,tier=tier,profile=exact_profile,review=review)
        product_quality.verify_staged(staged)
    # Unique evidence per attempt, same one-use marker across corrections.
    base = marker.parent / (marker.stem + "-" + str(time.time_ns()))
    log = Path(str(base) + ".jsonl")
    args = ["run", "--provider", "advisor", *profile, "--review-sha256", digest,
            "--once", str(marker), "--receipt-file", str(log)]
    if journal:
        args.extend(["--journal", journal])
    start = time.monotonic()
    proc = run(args, packet)
    result = json.loads(proc.stdout)
    receipt = json.loads(log.read_bytes())
    state = check_receipt(result, receipt, marker, proc.returncode, model, provider, effort)
    report = dict(state=state, tier=tier, model=model, provider=provider, effort=effort, receipt_file=log.name, seconds=round(time.monotonic()-start, 2))
    report["receipt"] = receipt
    report.update({key: receipt.get(key) for key in (
        "receipt_id", "served_model", "dispatch_count", "input_tokens", "output_tokens",
        "cached_tokens", "reasoning_tokens", "request_metrics")})
    if pqg is not None:
        report["review_sha256"] = digest
        product_quality.bind_consultation(pqg["candidate"],pqg["scratch"],pqg["slot"],report)
    if state == "advice-pending-verification":
        report["advice"] = result["contribution"]["text"]
    else:
        report["code"] = result.get("code")
    return report


def record_decision(scratch, report, reasons):
    verified = report["state"] == "advice-pending-verification"
    decision = "CONSULT" if verified else "UNAVAILABLE"
    fields = ("state", "code", "tier", "provider", "model", "served_model",
              "receipt_id", "receipt_file", "dispatch_count", "input_tokens",
              "output_tokens", "cached_tokens", "reasoning_tokens", "request_metrics", "issues")
    evidence = {key: report[key] for key in fields if key in report}
    evidence["trigger"] = reasons or ["authorized ask"]
    evidence["next"] = ("Verify advice locally" if verified else
                        "Unresolved decision. Reconcile provider and evidence before further calls.")
    with scratch.open("a", encoding="utf8") as note:
        note.write(f"\n- {decision} {json.dumps(evidence)}\n")


def recovery_lesson(scratch, trigger=None):
    """Bind Evo to this workspace, never to its default shared store."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from workspace import paths
    finally:
        sys.path.pop(0)

    task = scratch.parent.name
    memory, expected = paths(Path.cwd(), task, Path.home() / ".codex/project-notes")
    if scratch.resolve(strict=True) != expected or memory.parent.resolve() != memory.parent:
        raise ValueError("Unrecognized project scratch")
    home = memory.parent / "evo"
    if home.resolve() != home:
        raise ValueError("Unexpected lesson directory")
    binary = shutil.which("evo")
    if not binary:
        raise ValueError("Missing Evo")
    command = [binary, "lesson", str(Path(__file__).resolve().parents[1])]
    if trigger is None:
        command.extend(["--record", "--trust"])
        packet = sys.stdin.buffer.read(1048577)
    else:
        command.append("--lookup")
        packet = json.dumps(dict(zip(("operation", "symptom", "condition"), trigger))).encode()
    result = subprocess.run(command, env=dict(os.environ, EVO_HOME=str(home), EVO_PYTHON=sys.executable),
                            input=packet, capture_output=True, timeout=10, check=True)
    lesson = json.loads(result.stdout)["lesson"]
    if lesson is not None:
        if (not isinstance(lesson, dict) or set(lesson) != {"status", "diagnostic", "evidence", "failed"}
                or not isinstance(lesson["failed"], list) or len(lesson["failed"]) > 5
                or not all(re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,79}", name) for name in lesson["failed"])
                or lesson["status"] not in ("hypothesis", "priority")
                or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,79}", lesson["diagnostic"])
                or type(lesson["evidence"]) is not int
                or lesson["evidence"] < (2 if lesson["status"] == "priority" else 1)):
            raise ValueError("Invalid lesson")
    return lesson


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("failures", "minutes", "symptoms"):
        parser.add_argument("--" + key, type=int, default=0)
    parser.add_argument("--negligible", action="store_true")
    parser.add_argument("--replacement", action="store_true")
    parser.add_argument("--authorized-slot", type=int, choices=range(1, 21))
    parser.add_argument("--attach", action="append", default=[])
    parser.add_argument("--tier", choices=["routine", "strong"], default="routine")
    parser.add_argument("--journal")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--lesson", nargs=3, metavar=("OPERATION", "SYMPTOM", "CONDITION"))
    mode.add_argument("--record-recovery", action="store_true")
    parser.add_argument("--pqg-candidate")
    parser.add_argument("--pqg-project-root", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    reasons = triggers(args.failures, args.minutes, args.symptoms, args.negligible, args.replacement)
    if args.scratch.name != "SCRATCH.md" or not args.scratch.is_file():
        parser.error("supply the current task SCRATCH.md")
    if bool(args.pqg_candidate) != bool(args.pqg_project_root) or (args.pqg_candidate and not args.authorized_slot):
        parser.error("PQG candidate requires project root and existing authorized ordinary slot")
    if args.authorized_slot and (args.lesson or args.record_recovery):
        parser.error("Lesson operations are offline only")
    if not args.authorized_slot:
        report = {"action": "consult-before-edit" if reasons else "normal-triage", "reasons": reasons}
        if args.lesson or args.record_recovery:
            try:
                report["lesson"] = recovery_lesson(args.scratch, args.lesson)
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
                report["lesson_unavailable"] = True
                if args.record_recovery:
                    print(json.dumps(report))
                    return 3
        print(json.dumps(report))
        return 2 if reasons else 0
    skill = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf8")
    if args.authorized_slot > 1 and "up to 20 focused consultations per task" not in skill:
        parser.error("this bundle only permits one ordinary consultation")
    marker = args.scratch.with_name(f"consultation.{args.authorized_slot:02}.once")
    packet = sys.stdin.buffer.read()
    pqg = ({"candidate":args.pqg_candidate,"scratch":args.scratch,"root":args.pqg_project_root,
            "slot":args.authorized_slot} if args.pqg_candidate else None)
    try:
        report = consult(packet, marker, args.attach, args.journal, tier=args.tier, pqg=pqg)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        record_decision(args.scratch, dict(state="unknown", tier=args.tier), reasons)
        raise
    record_decision(args.scratch, report, reasons)
    print(json.dumps(dict(report, reasons=reasons)))
    return 0 if "advice" in report else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        sys.exit(f"Hold and reconcile before any further dispatch: {exc}")
