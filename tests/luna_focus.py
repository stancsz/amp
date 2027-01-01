"""Local, disposable task fixtures for both AMP layouts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

scripts = Path(sys.argv[1] if len(sys.argv) > 1 else "skills/amp/scripts").resolve()
sys.path.insert(0, str(scripts))
import focus


def check(report, expected, rev=None):
    result = subprocess.run([sys.executable, "-I", "-B", scripts / "delivery_gate.py",
                             "--task", "trial", "--revision", rev or focus.revision(path)],
                            input=json.dumps(report), text=True, capture_output=True)
    assert result.returncode == {"REASSESS": 2, "CONTINUE": 1}.get(expected, 0), result
    assert json.loads(result.stdout)["decision"] == expected, result


with tempfile.TemporaryDirectory() as tmp:
    old = Path.cwd()
    os.chdir(tmp)
    os.environ.update(AMP_NOTES_DIR=tmp, CODEX_HOME=tmp)
    os.environ.pop("AMP_TASK_SCRATCH", None)
    try:
        start = focus.start("trial")
        path = Path(start["scratch"])
        if (scripts / "checkpoints.py").is_file():
            assert "--local begin" in start["next_step"] and "commitment" in start["next_step"]
        else:
            assert start["missing_checkpoints"] == [] and "Outcomes" in start["next_step"]
        labels = ["Native UI", "Documents", "Consent", "Mock errors"]
        rows = {k: dict(state="verified", current=True, evidence="fixture passed") for k in labels}
        report = dict(required=labels, outcomes=rows)
        original = start["scratch_text"]
        body = original.replace("## Outcomes", "## Outcomes\n" + "\n".join("- [ ] " + k for k in labels))
        path.write_text(body, encoding="utf-8")
        if (scripts / "checkpoints.py").exists():
            import checkpoints
            marker = checkpoints.marker("trial")
            ledger = checkpoints.ledger_path(path)
            saved = ledger.read_bytes()
            for replacement in ("", marker + "\n" + marker, checkpoints.marker("wrong")):
                path.write_text(body.replace(marker, replacement), encoding="utf-8")
                damaged = path.read_bytes()
                try:
                    focus.start("trial")
                    raise AssertionError("accepted bad marker")
                except ValueError as exc:
                    assert marker in str(exc)
                assert ledger.read_bytes() == saved and path.read_bytes() == damaged
            path.write_text(body, encoding="utf-8")
            check(report, "REASSESS")
            proof = Path(tmp) / "control.txt"
            proof.write_bytes(b"fixture")
            assert set(start["missing_checkpoints"]) == set(checkpoints.KINDS)

            def record(kind, *flags, expected=0):
                result = subprocess.run([sys.executable, "-I", "-B", scripts / "focus.py",
                                         "trial", "--record", kind, "control.txt",
                                         "test", "offline fixture", *flags],
                                        text=True, capture_output=True)
                assert result.returncode == expected, result
                if expected and kind == "recovery":
                    assert "--routine --no-stall" in result.stderr

            record("taste", "--routine", expected=2)
            record("recovery", "--routine", expected=2)
            record("recovery", "--no-stall", expected=2)
            record("commitment", expected=2)
            assert ledger.read_bytes() == saved
            for kind in checkpoints.KINDS:
                flags = {"taste": ["--technical"], "recovery": ["--no-stall"]}.get(kind, [])
                record(kind, "--material" if kind == "commitment" else "--routine", *flags)
            assert focus.start("trial")["missing_checkpoints"] == []
            proof.write_bytes(b"changed")
            assert not checkpoints.audit(path, "trial")["ok"]
            proof.write_bytes(b"fixture")
            print("PASS marker integrity and ledger controls")
        state = focus.start("trial")
        assert state["open"] == labels and "open outcomes" in state["next_step"]
        check(report, "REASSESS")
        ready = {k: dict(state="ready", next="test", authorized=True) for k in labels}
        ready[labels[0]] = dict(state="permission", evidence="waiting", unlock="owner approval")
        check(dict(report, outcomes=ready), "CONTINUE")
        checked = body
        for k in labels:
            checked = checked.replace("- [ ] " + k, "- [x] " + k + " | fixture passed")
        path.write_text(checked, encoding="utf-8")
        check(report, "COMPLETE")
        assert "delivery_gate.py" in focus.start("trial")["next_step"]
        rev = focus.start("trial")["revision"]
        check(dict(required=labels[:1], outcomes={labels[0]: rows[labels[0]]}), "REASSESS")
        check(dict(report, task_id="other"), "REASSESS")
        for change in (dict(current=False), dict(evidence="different"), dict(receipt={})):
            check(dict(report, outcomes={**rows, labels[0]: dict(rows[labels[0]], **change)}), "REASSESS")
        os.environ["AMP_TASK_SCRATCH"] = str(old / "SCRATCH.md")
        check(report, "REASSESS")
        os.environ.pop("AMP_TASK_SCRATCH")
        path.write_text(checked + "\nNew request v3\n", encoding="utf-8")
        check(report, "REASSESS", rev)
        check({"stop": True}, "STOP", rev)
        path.write_text(body, encoding="utf-8")
        check(report, "REASSESS")
        print("PASS open, ready before wait, complete, subset, wrong task, stale evidence, receipt, environment, v3, stop")
        if (scripts / "thread_guard.py").exists():
            import thread_guard as guard
            event = dict(session_id="test", cwd=tmp, hook_event_name="PreToolUse", tool_name="Edit", tool_input={})
            guard.handle(dict(event, hook_event_name="UserPromptSubmit", prompt="fixture"))
            guard.handle(dict(event, turn_id="first"))
            warning = guard.handle(dict(event, turn_id="second"))["hookSpecificOutput"]
            assert "permissionDecision" not in warning and "No authority transferred" in warning["additionalContext"]
            guard.handle(dict(event, hook_event_name="SessionStart", source="resume"))
            assert guard.handle(dict(event, turn_id="second")).get("hookSpecificOutput", {}).get("permissionDecision") != "deny"
            assert "AMP warning:" not in str(guard.handle(dict(event, turn_id="second")))
            print("PASS unconfirmed identity and advisory resume")
    finally:
        os.chdir(old)
