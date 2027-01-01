"""One local read for task startup/resume and revision-bound delivery."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workspace


def revision(path):
    digest = hashlib.sha256()
    for item in (path, path.with_name("checkpoints.jsonl"), path.with_name("review.json")):
        digest.update(hashlib.sha256(item.read_bytes()).digest() if item.exists() else b"-")
    return digest.hexdigest()


def inspect_notes(path, task, missing=None):
    text = path.read_text(encoding="utf-8")
    if text.splitlines()[:1] != ["# Task " + task]:
        raise ValueError("Wrong task heading. Restore the assigned scratch.")
    marker = "<!-- amp-checkpoints: " + task + " -->"
    if path.with_name("checkpoints.jsonl").exists() or "<!-- amp-checkpoints:" in text:
        if text.count("<!-- amp-checkpoints:") != 1 or text.splitlines().count(marker) != 1:
            raise ValueError(f"Restore exactly one {marker} from verified notes at {path}. Preserve checkpoints.jsonl.")
        if not (HERE / "checkpoints.py").is_file():
            raise ValueError("Resume with the checkpoint-enabled AMP installation that owns these notes")
        from checkpoints import audit
        status = audit(path, task)
        if missing is not None:
            missing.extend(status["missing"])
        if not status["ok"]:
            raise ValueError(str(status["errors"]))
    for line in text.splitlines():
        if line.startswith("AMP local evidence: "):
            evidence = json.loads(line.partition(": ")[2])
            if not isinstance(evidence, dict) or not evidence:
                raise ValueError("Invalid local evidence")
            for name, expected in evidence.items():
                file = Path(name).resolve()
                if (not file.is_relative_to(Path.cwd()) or not file.is_file()
                        or hashlib.sha256(file.read_bytes()).hexdigest() != expected):
                    raise ValueError("Changed local evidence. Recheck " + name)
    sections = re.split(r"(?m)^## ", text)
    bodies = [s.splitlines()[1:] for s in sections[1:] if s.splitlines()[:1] == ["Outcomes"]]
    if len(bodies) != 1:
        raise ValueError("Expected one Outcomes section")
    rows = {}
    for line in bodies[0]:
        if not line.strip():
            continue
        match = re.fullmatch(r"- \[([ xX])\] (.+)", line.strip())
        if not match:
            raise ValueError("Invalid outcome: " + line)
        label, _, proof = match[2].partition("|")
        label = label.strip()
        if not label or label in rows or (match[1] != " " and not proof.strip()):
            raise ValueError("Missing label, duplicate outcome or missing evidence: " + line)
        rows[label] = None if match[1] == " " else proof.strip()
    return text, rows


def start(task, brief=False):
    inputs = Path.cwd(), task, workspace.notes_base(Path.cwd())
    if hasattr(workspace, "project_workspace"):
        memory, path, _ = workspace.project_workspace(*inputs)
    else:
        memory, path = workspace.scaffold(*inputs)
    rev = revision(path)
    memory_bytes = memory.read_bytes()
    memory_sha256 = hashlib.sha256(memory_bytes).hexdigest()
    missing = []
    text, rows = inspect_notes(path, task, missing)
    if revision(path) != rev or memory.read_bytes() != memory_bytes:
        raise ValueError("Notes changed during read. Refresh focus.")
    versions = {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()[:12]
                for name in ("workspace.py", "delivery_gate.py", "focus.py", "checkpoints.py", "thread_guard.py")
                if (HERE / name).is_file()}
    planning = [k for k in ("decomposition", "taste", "commitment") if k in missing]
    begin_hint = (
        "For fresh bounded work use --local begin STABLE_INPUT BASELINE APPROACH LABEL [LABEL ...] once. "
        "STABLE_INPUT must be an unchanged project file path, never the revision. "
    )
    if planning and not rows and missing == ["decomposition", "taste", "commitment", "recovery", "acceptance"]:
        next_step = begin_hint + "This records decomposition, taste and commitment."
    elif planning:
        next_step = "Use full procedures to record " + ", ".join(planning) + " before editing."
    elif not rows:
        next_step = begin_hint + "Otherwise list requested outcomes under ## Outcomes before editing."
    elif any(v is None for v in rows.values()):
        next_step = "Verify open outcomes and update scratch before delivery."
    elif missing and "<!-- amp-local-finish " in text and not path.with_name("review.json").exists():
        next_step = "For interrupted clean delivery use --local resume-finish with this revision and identical file/proof pairs."
    elif missing:
        next_step = "Record outstanding decisions before delivery."
    else:
        next_step = "Check all evidence and run delivery_gate.py with this task and revision."
    pending = pending_astra(text, rows, path.with_name("checkpoints.jsonl"))
    if pending:
        next_step = "Verify Astra guidance against checked outcomes for " + ", ".join(pending)
    if brief:
        return dict(task=task, revision=rev, next_step=next_step, pending=pending,
                    memory_sha256=memory_sha256, guidance=brief_guidance(text), open=[k for k, v in rows.items() if v is None])
    return dict(task=task, next_step=next_step, missing_checkpoints=missing, revision=rev, scratch=str(path), memory=str(memory),
                memory_text=memory_bytes.decode("utf-8"), memory_sha256=memory_sha256, scratch_text=text,
                open=[k for k, v in rows.items() if v is None], versions=versions)


def astra_guidance(text):
    guidance = {}
    for line in text.splitlines():
        if line.startswith("- CONSULT {"):
            call = json.loads(line.removeprefix("- CONSULT "))
            if call.get("tier") == "strong" and "guidance" in call:
                key = call["receipt_id"]
                if guidance.setdefault(key, call["guidance"]) != call["guidance"]:
                    raise ValueError("Conflicting guidance for " + key)
    return guidance


def brief_guidance(text):
    items = astra_guidance(text)
    for line in text.splitlines():
        if line.startswith("- ASTRA "):
            note = json.loads(line.removeprefix("- ASTRA "))
            key = note["receipt_id"]
            if "exception" in note:
                items.pop(key, None)
            elif "direction" in note:
                items.setdefault(key, {"direction": note["direction"]})
    return items


def pending_astra(text, rows, ledger=None):
    """Match strong advice to a checked outcome, including on resume."""
    guidance = astra_guidance(text)
    required, aligned = set(), set()
    if ledger and ledger.exists():
        for line in ledger.read_text(encoding="utf8").splitlines():
            row = json.loads(line)
            decision = row.get("decision", {})
            if decision.get("status") == "CONSULTED" and decision.get("tier") == "strong":
                marker = row["event"]["receipt"]["marker"]["path"]
                required.add(Path(marker).read_text(encoding="utf8").strip())
    for line in text.splitlines():
        if line.startswith("- CONSULT {"):
            call = json.loads(line.removeprefix("- CONSULT "))
            if call.get("tier") == "strong":
                required.add(call["receipt_id"])
        elif line.startswith("- ASTRA "):
            note = json.loads(line.removeprefix("- ASTRA "))
            def filled(key):
                return isinstance(note.get(key), str) and note[key].strip()
            original = guidance.get(note.get("receipt_id"))
            if original:
                if note.setdefault("direction", original["direction"]) != original["direction"] and "exception" not in note:
                    raise ValueError("Explain the changed Astra direction")
            if not all(filled(k) for k in ("receipt_id", "direction", "action", "outcome")):
                raise ValueError("Incomplete Astra guidance record")
            if "exception" in note and (note["exception"] not in
                    ("user", "authority", "evidence", "infeasible") or not filled("reason")):
                raise ValueError("Explain the departure from Astra with evidence")
            aligned.discard(note["receipt_id"])
            if rows.get(note["outcome"]):
                aligned.add(note["receipt_id"])
    return sorted(required - aligned)


def bound(report, task, rev, decide):
    if isinstance(report, dict) and report.get("stop") is True:
        return decide(report)
    path = workspace.paths(Path.cwd(), task, workspace.notes_base(Path.cwd()))[1]
    if not isinstance(report, dict) or report.get("task_id", task) != task:
        raise ValueError("Task mismatch")
    for supplied in (report.get("scratch", str(path)), os.environ.get("AMP_TASK_SCRATCH", str(path))):
        if Path(supplied) != path:
            raise ValueError("Scratch mismatch")
    if revision(path) != rev:
        raise ValueError("Stale revision. Refresh focus and recheck changed evidence.")
    text, rows = inspect_notes(path, task)
    if not rows or report.get("required") != list(rows):
        raise ValueError("Use every outcome in scratch order. Keep QA subsets in their own task.")
    decision, details = decide(dict(report, scratch=str(path), task_id=task))
    for label, proof in rows.items():
        row = report["outcomes"][label]
        if row["state"] == "verified":
            if not proof or row["evidence"] != proof:
                raise ValueError("Reconcile scratch evidence for " + label)
        elif proof:
            raise ValueError("Reopen changed outcome in scratch: " + label)
    if decision == "COMPLETE":
        pending = pending_astra(text, rows, path.with_name("checkpoints.jsonl"))
        if pending:
            raise ValueError("Missing Astra alignment for " + ", ".join(pending))
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as messages:
            if workspace.remaining(path):
                raise ValueError(messages.getvalue().strip())
    if revision(path) != rev:
        raise ValueError("Task changed during delivery. Refresh focus.")
    return decision, details


def deliver(decide):
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    try:
        decision, details = bound(json.load(sys.stdin), args.task, args.revision, decide)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as error:
        decision, details = "REASSESS", [str(error)]
    print(json.dumps(dict(decision=decision, details=details, task=args.task, revision=args.revision)))
    return {"REASSESS": 2, "CONTINUE": 1}.get(decision, 0)


def record_local(task, kind, file, choice, result, material, technical, clear):
    """Record one explicit local judgment through the installed evaluator."""
    if not (HERE / "checkpoints.py").is_file():
        raise ValueError("This installation has no checkpoint evaluator")
    from checkpoints import record
    if (kind == "taste") != technical or (kind == "recovery") != clear:
        raise ValueError("For routine nondelegated taste use --routine --technical. For routine zero-stall recovery use --routine --no-stall. Otherwise check checkpoints.py.")
    path = workspace.paths(Path.cwd(), task, workspace.notes_base(Path.cwd()))[1]
    missing = []
    text, rows = inspect_notes(path, task, missing)
    if ("<!-- amp-local-begin -->" in text and kind in ("decomposition", "taste", "commitment")
            and kind not in missing and rows and not any(rows.values())):
        raise ValueError("Planning already recorded. For unchanged work use the begin revision and finish-clean. Use full checkpoint procedures for changed decisions.")
    evidence = Path(file).resolve(strict=True)
    if not evidence.is_file() or not evidence.is_relative_to(Path.cwd().resolve()):
        raise ValueError("Use a regular project evidence file")
    event = dict(id=kind, kind=kind, problem=task, material=material, choice=choice,
                 reason=result, local_check=file, local_result=result,
                 evidence={str(evidence): hashlib.sha256(evidence.read_bytes()).hexdigest()})
    if technical:
        event.update(delegated=False)
    if clear:
        event.update(related=False, negligible=False, sol_failed=False,
                     consequential=False, failures=0, minutes=0)
    return record(path, task, event)


def local_batch(task, args):
    """Fresh technical work or completion of its interrupted clean delivery."""
    import delivery_gate
    state = start(task)
    path = Path(state["scratch"])
    text, rows = inspect_notes(path, task)
    ledger = path.with_name("checkpoints.jsonl").exists()
    if path.with_name("review.json").exists() or state["scratch_text"] != text:
        raise ValueError("Use full review procedure")
    missing = state["missing_checkpoints"]
    def replace(old, new):
        if text.count(old) != 1 or revision(path) != state["revision"]:
            raise ValueError("Changed task. Refresh and use full procedure.")
        fd, tmp = tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                out.write(text.replace(old, new))
            if revision(path) != state["revision"]:
                raise ValueError("Changed task. Refresh focus.")
            os.replace(tmp, path)
        finally:
            Path(tmp).unlink(missing_ok=True)

    def receipt(hashes):
        return "" if ledger else "AMP local evidence: " + json.dumps(hashes) + "\n"

    def record(kind, file, choice, reason, material=False):
        if ledger:
            result = record_local(task, kind, file, choice, reason, material,
                                  kind == "taste", kind == "recovery")
            if result["status"] not in ("NOT_APPLICABLE", "LOCAL_RESOLVED"):
                raise ValueError(str(result))

    if not args or any(not x.strip() or len(x.splitlines()) != 1 or x != x.strip() or "|" in x for x in args):
        raise ValueError("Use nonempty single-line arguments without pipes")
    if args[0] == "begin":
        _, file, baseline, approach, *labels = args
        if (not labels or len(set(labels)) != len(labels) or rows or
                ledger and missing != ["decomposition", "taste", "commitment", "recovery", "acceptance"]):
            raise ValueError("Fresh task and unique outcome labels required")
        if not Path(file).is_file() or not Path(file).resolve(strict=True).is_relative_to(Path.cwd()):
            raise ValueError("Use --local begin with an unchanged project file path first. The revision belongs to finish-clean. No planning recorded.")
        plan = "Goal and checks: " + ", ".join(labels) + "\nBaseline: " + baseline
        plan += "\nNext: " + approach + "\nLocal technical work. 0/20 consultations used.\n"
        if not ledger:
            plan += receipt({str(Path(file).resolve()): hashlib.sha256(Path(file).read_bytes()).hexdigest()})
        plan += "<!-- amp-local-begin -->\n\n## Outcomes\n"
        replace("## Outcomes\n", plan + "".join("- [ ] " + k + "\n" for k in labels))
        record("decomposition", file, ", ".join(labels), baseline)
        record("taste", file, approach, "Technical, no delegated preference")
        record("commitment", file, approach, baseline, True)
        return dict(revision=revision(path), ordered=list(labels),
                    next_step="Planning recorded. Do not repeat --record or edit notes. Check outputs against original inputs and requested scope, including unchanged values, then use --local finish-clean with this revision and one file/proof pair per label. On failure check stalls.md. After exactly one corrected routine failure, zero stalled minutes and all flags false, use --local finish-recovered REV ATTEMPT_ID 'CAUSE_AND_RETEST' then the same file/proof pairs. Otherwise use full recovery.")
    if args[0] not in ("finish-clean", "finish-recovered", "resume-finish"):
        raise ValueError("Expected begin, finish-clean, finish-recovered or resume-finish")
    action, rev, *pairs = args
    resume = action == "resume-finish"
    recovered = action == "finish-recovered"
    observation = "No unexpected failures or stalls."
    if recovered:
        attempt, diagnostic, *pairs = pairs
        observation = f"One routine failure ({attempt}), zero stalled minutes, all flags false. Cause and retest: {diagnostic}"
    pending = ["recovery", "acceptance"]
    if (rev != state["revision"] or text.count("<!-- amp-local-begin -->") != 1 or not rows
            or len(pairs) != 2 * len(rows)
            or (not resume and (any(rows.values()) or ledger and missing != pending))
            or (resume and missing not in (pending, ["acceptance"], []))):
        raise ValueError("Check revision, pending decisions and one file/proof pair per outcome")
    files = [Path(f).resolve(strict=True) for f in pairs[::2]]
    if any(not f.is_file() or not f.is_relative_to(Path.cwd()) or path.parent in f.parents for f in files):
        raise ValueError("Use verified project outputs")
    hashes = {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    proofs = dict(zip(rows, pairs[1::2]))
    old = "".join("- [ ] " + k + "\n" for k in rows)
    new = "".join("- [x] " + k + " | " + v + "\n" for k, v in proofs.items())
    signature = hashlib.sha256(json.dumps([task, list(map(str, files)), proofs, hashes]).encode()).hexdigest()
    finish = (new + "\n## Local verification\nVerified outputs. " + observation + " No follow-up in scope.\n"
              + "AMP local evidence: " + json.dumps(hashes) + "\n"
              + "<!-- amp-local-finish " + signature + " -->\n")
    if resume:
        if rows != proofs or text.count("<!-- amp-local-finish ") != 1 or finish not in text:
            raise ValueError("Resume requires the original verified outputs and proofs")
    else:
        replace(old, finish)
    if recovered and ledger:
        from checkpoints import record as submit
        event = dict(id="recovery", kind="recovery", problem=task, material=False,
                     attempt=attempt, failures=1, minutes=0, related=False, negligible=False,
                     sol_failed=False, consequential=False, choice="Proceed after retest",
                     reason=observation, local_check=str(files), local_result=diagnostic, evidence=hashes)
        if submit(path, task, event)["status"] not in ("NOT_APPLICABLE", "LOCAL_RESOLVED"):
            raise ValueError("Check recovery decision")
    elif "recovery" in missing:
        record("recovery", str(files[0]), "Proceed", "Zero unexpected failures or stalled minutes, all flags false")
    if ledger and "acceptance" in missing:
        from checkpoints import record as submit
        event = dict(id="acceptance", kind="acceptance", problem=task, material=True,
                     choice="Accept verified local scope", reason=str(proofs), local_check=str(files),
                     local_result=str(proofs), evidence=hashes)
        if submit(path, task, event)["status"] != "LOCAL_RESOLVED":
            raise ValueError("Check acceptance decision")
    final = revision(path)
    report = dict(required=list(rows), outcomes={k:dict(state="verified",current=True,evidence=v)
                                                for k,v in proofs.items()})
    decision, details = bound(report, task, final, delivery_gate.decide)
    if any(hashlib.sha256(Path(f).read_bytes()).hexdigest() != h for f,h in hashes.items()):
        raise ValueError("Outputs changed during delivery")
    return dict(task=task, revision=final, decision=decision, details=details)



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("--brief", action="store_true", help="Show decisions and open checks only")
    parser.add_argument("--local", nargs="+")
    parser.add_argument("--record", nargs=4, metavar=("KIND", "FILE", "CHOICE", "RESULT"))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--material", action="store_true")
    group.add_argument("--routine", action="store_true")
    parser.add_argument("--technical", action="store_true", help="taste is not delegated")
    parser.add_argument("--no-stall", action="store_true", help="zero failures/minutes, all recovery flags false")
    args = parser.parse_args()
    if bool(args.record) != (args.material or args.routine) or (
            not args.record and (args.technical or args.no_stall)):
        parser.error("Use --record KIND FILE CHOICE RESULT with --material or --routine. "
                     "For routine zero-stall recovery include both --routine --no-stall.")
    try:
        if args.local:
            if args.record:
                parser.error("Choose one operation")
            result = local_batch(args.task, args.local)
            print(json.dumps(result))
            sys.exit(0 if result.get("decision", "COMPLETE") == "COMPLETE" else 2)
        if args.record:
            decision = record_local(args.task, *args.record, args.material, args.technical, args.no_stall)
            print(json.dumps(decision))
            if decision["status"] not in ("NOT_APPLICABLE", "LOCAL_RESOLVED"):
                sys.exit(2)
        else:
            print(json.dumps(start(args.task, args.brief)))
    except (OSError, ValueError, KeyError, TypeError, ImportError) as error:
        parser.error(str(error))
