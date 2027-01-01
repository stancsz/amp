"""A clean local batch still passes through the same decision and delivery gates."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1] if len(sys.argv)>1 else "skills/amp/scripts").resolve()))
import focus


def reject(*args):
    try:
        focus.local_batch("trial", args)
    except ValueError:
        return
    raise AssertionError(args)


with tempfile.TemporaryDirectory() as tmp:
    old = Path.cwd()
    os.chdir(tmp)
    os.environ.update(AMP_NOTES_DIR=tmp, CODEX_HOME=tmp)
    os.environ.pop("AMP_TASK_SCRATCH", None)
    try:
        Path("policy").write_text("fixed")
        Path("output").write_text("done")
        fresh = focus.start("trial")
        assert "--local begin STABLE_INPUT" in fresh["next_step"]
        reject("begin", fresh["revision"], "baseline", "approach", "outcome")
        assert focus.start("trial")["revision"] == fresh["revision"]
        begin = ["begin", "policy", "missing output", "apply policy", "file", "checks"]
        reject(*begin, "file")
        rev = focus.local_batch("trial", begin)["revision"]
        reject(*begin)
        if (focus.HERE / "checkpoints.py").exists():
            try:
                focus.record_local("trial", "decomposition", "policy", "repeat", "again", False, False, False)
            except ValueError as exc:
                assert "already recorded" in str(exc)
            else:
                raise AssertionError("duplicate planning invalidated batch")
            assert focus.start("trial")["revision"] == rev
        finish = ["finish-clean", rev, "output", "matches", "policy", "checked"]
        reject(*finish[:-2])
        reject("finish-clean", "old", *finish[2:])
        Path("policy").write_text("changed")
        reject(*finish)
        Path("policy").write_text("fixed")
        result = focus.local_batch("trial", finish)
        assert result["decision"] == "COMPLETE", result
        reject(*finish)
        retry = focus.local_batch("retry", begin)["revision"]
        recovered = ["finish-recovered", retry, "parse-1", "checked input and retested", *finish[2:]]
        assert focus.local_batch("retry", recovered)["decision"] == "COMPLETE"
        notes = Path(focus.start("retry")["scratch"])
        assert "One routine failure (parse-1)" in notes.read_text(encoding="utf8")
        ledger = notes.with_name("checkpoints.jsonl")
        if ledger.exists():
            import json
            events = [json.loads(line).get("event", {}) for line in ledger.read_text().splitlines()]
            assert any(e.get("attempt") == "parse-1" and e["failures"] == 1 for e in events)
        Path("output").write_text("changed")
        try:
            focus.start("trial")
        except ValueError:
            pass
        else:
            raise AssertionError("stale output")
        if (focus.HERE / "checkpoints.py").exists():
            import checkpoints
            from unittest.mock import patch
            original = checkpoints.record
            def interrupt(*args, **kwargs):
                if args[2]["kind"] == "acceptance":
                    raise InterruptedError
                return original(*args, **kwargs)
            Path("output").write_text("done")
            rev = focus.local_batch("recover", begin)["revision"]
            with patch.object(checkpoints, "record", interrupt):
                try:
                    focus.local_batch("recover", ["finish-clean", rev, *finish[2:]])
                except InterruptedError:
                    pass
            state = focus.start("recover")
            assert state["missing_checkpoints"] == ["acceptance"]
            resume = ["resume-finish", state["revision"], *finish[2:]]
            for bad in ([resume[0], rev, *resume[2:]], [*resume[:-1], "other"], resume):
                if bad == resume:
                    Path("output").write_text("changed")
                try:
                    focus.local_batch("recover", bad)
                except ValueError:
                    continue
                raise AssertionError(bad)
            Path("output").write_text("done")
            assert focus.local_batch("recover", resume)["decision"] == "COMPLETE"
            assert not focus.start("recover")["missing_checkpoints"]
            print("PASS interrupted acceptance and changed evidence")
        print("PASS batch delivery, revision, evidence, scope and replay")
    finally:
        os.chdir(old)
