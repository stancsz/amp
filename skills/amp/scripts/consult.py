"""Offline stuck check and single reviewed tiered ask. Never retries a run."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

MODEL = "gpt-6.2-sol"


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
    if (code == 0 and marker.is_file() and count == 1
            and result.get("status") == receipt.get("outcome") == "completed"
            and receipt.get("provider") == provider
            and receipt["profile"]["effort"] == effort
            and receipt.get("served_model") == receipt["profile"]["model"] == model
            and answer.get("type") == "insight" and isinstance(answer.get("text"), str)
            and answer["text"].strip()):
        return "advice-pending-verification"
    return "spent" if count == 1 and marker.is_file() else "unknown"


def consult(packet, marker, attachments, journal, run=invoke, tier="routine"):
    if marker.with_name("consultation.once").exists() and marker.name == "consultation.01.once":
        raise ValueError("legacy intent occupies first slot")
    if marker.exists() or not marker.with_name("SCRATCH.md").is_file():
        raise ValueError("check scratch and existing intent before dispatch")
    if json.loads(packet)["operation"] != "ask":
        raise ValueError("diagnostic ask required")
    config = run(["config", "resolve", "--operation", "ask", "--tier", tier])
    if config.returncode:
        raise ValueError("tier configuration rejected")
    resolved = json.loads(config.stdout)
    provider, model, effort = resolved["provider"], resolved["model"], resolved["effort"]
    if provider not in ("codex", "openrouter", "openai-compatible"):
        raise ValueError("unsupported tier provider")
    if provider != "codex" and attachments:
        raise ValueError("external tiers are text only")
    profile = ["--request", "-", "--tier", tier, "--model", model, "--effort", effort,
               "--timeout-ms", "120000", "--context", "4096", "--prompt-tokens", "2000", "--answer", "600"]
    for path in attachments:
        profile.extend(["--attach", path])
    validated = run(["validate", "--review", *profile], packet)
    review = json.loads(validated.stdout)
    digest = review.get("review_sha256", "")
    if (validated.returncode or review.get("valid") is not True
            or review.get("model") != model or review.get("operation") != "ask"
            or not re.fullmatch("[0-9a-f]{64}", digest)):
        raise ValueError("invalid local review; no run attempted")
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
    if state == "advice-pending-verification":
        report["advice"] = result["contribution"]["text"]
    else:
        report["code"] = result.get("code")
    return report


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
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    reasons = triggers(args.failures, args.minutes, args.symptoms, args.negligible, args.replacement)
    if args.scratch.name != "SCRATCH.md" or not args.scratch.is_file():
        parser.error("supply the current task SCRATCH.md")
    if args.authorized_slot is not None and (args.lesson or args.record_recovery):
        parser.error("Lesson operations are offline only")
    if not args.authorized_slot:
        report = {"action": "consult-before-edit" if reasons else "normal-triage",
                  "reasons": reasons}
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
    report = consult(sys.stdin.buffer.read(), marker, args.attach, args.journal, tier=args.tier)
    print(json.dumps(dict(report, reasons=reasons)))
    return 0 if "advice" in report else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        sys.exit(f"Hold and reconcile before any further dispatch: {exc}")
