"""Create a private amp workspace without replacing existing notes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def notes_base(project):
    override = os.environ.get("AMP_NOTES_DIR")
    if override:
        path = Path(override).expanduser()
        return (path if path.is_absolute() else project / path).resolve()
    return project / ".amp" / "private-notes"


def paths(project, task, base):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", task):
        raise ValueError("Use a lowercase task slug of up to 80 characters")
    project = project.resolve(strict=True)
    key = os.path.normcase(str(project)).encode("utf-8")
    root = base / hashlib.sha256(key).hexdigest()[:20]
    scratch = root / "tasks" / task / "SCRATCH.md"
    return root / "MEMORY.md", scratch


def remaining(scratch, inspected_now=None, policy_path=None):
    from checkpoints import participates, audit
    result = None
    try:
        if participates(scratch):
            result = audit(scratch, scratch.parent.name)
            if not result["ok"]:
                print("Checkpoint history requires repair:", json.dumps(result["errors"]))
                return 2
    except (OSError, ValueError, TypeError, KeyError) as error:
        print("Checkpoint history unavailable:", error)
        return 2
    if not scratch.is_file():
        print("No outcomes. Read or create the task plan first.")
        return 2
    sections = re.split(r"(?m)^## ", scratch.read_text(encoding="utf-8"))
    bodies = [s.splitlines()[1:] for s in sections[1:] if s.splitlines()[:1] == ["Outcomes"]]
    rows = [line.strip() for body in bodies for line in body if line.strip()]
    if len(bodies) != 1 or not rows:
        print("No outcomes or duplicate Outcomes section. Reconcile the original request.")
        return 2
    status = 0
    expected = []
    opened = set()
    for row in rows:
        match = re.fullmatch(r"- \[([ xX])\] (.+)", row)
        if not match or not match[2].partition("|")[0].strip():
            print("Invalid outcome:", row)
            status = 2
            continue
        label = match[2].partition("|")[0].strip()
        expected.append(label)
        if match[1] == " ":
            opened.add(label)
            if inspected_now is None:
                print(row)
            status = max(status, 1)
        elif not match[2].partition("|")[2].strip():
            print("Missing evidence:", row)
            status = 2
    if status == 0 and result is not None and result["missing"]:
        print("Checkpoint decisions missing:", ", ".join(result["missing"]))
        return 2
    if status == 0 and (scratch.parent / "review.json").exists():
        try:
            from review import gate
            gate(scratch.parent)
        except (ImportError, OSError, ValueError, KeyError, TypeError, StopIteration) as error:
            print("Review pending:", error)
            return 2
    if inspected_now is not None and status != 2:
        try:
            if policy_path is not None:
                import checkpoint_policy
                policy = json.loads(Path(policy_path).read_text(encoding="utf-8"))
                if (not isinstance(policy, dict)
                        or policy.get("acceptance", {}).get("required") != expected
                        or [row.get("id") for row in policy.get("decomposition", {}).get("outcomes", [])]
                        != expected):
                    raise ValueError("Policy outcomes must match the scratch Outcomes in order")
                decision = checkpoint_policy.checkpoint(policy)
                if decision["status"] != "ready":
                    print(json.dumps(dict(policy=decision)))
                    return 1
            record = scratch.with_name("evidence.json")
            evidence = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
            if not isinstance(evidence, dict):
                raise ValueError("Expected an evidence object")
            estimates = scratch.with_name("candidates.json")
            candidates = json.loads(estimates.read_text(encoding="utf-8")) if estimates.exists() else {}
            packet = dict(expected=expected, inspected_now=inspected_now, candidates=candidates,
                          evidence={k: evidence[k] for k in expected if k not in opened and k in evidence})
            result = subprocess.run(["amp", "verify", "outcomes", "--request", "-"],
                                    input=json.dumps(packet).encode(), stdout=subprocess.PIPE)
            sys.stdout.buffer.write(result.stdout)
            sys.stdout.buffer.flush()
            try:
                response = json.loads(result.stdout)
                next_label = response.get("priority", {}).get("next")
                if (result.returncode == 1 and response.get("status") == "failed"
                        and isinstance(next_label, str) and next_label.strip()):
                    print("CONTINUE - Execute the next authorized action now, verify its result and checkpoint again before ending the turn.",
                          file=sys.stderr)
            except (ValueError, AttributeError, TypeError):
                pass
            return result.returncode
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as error:
            print("Checkpoint unavailable:", error)
            return 2
    if not status:
        print("All listed outcomes marked. Check evidence against the original request.")
    return status


def scaffold(project, task, base):
    memory, scratch = paths(project, task, base)
    memory.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    ignore = memory.parent / ".gitignore"
    try:
        with ignore.open("x", encoding="utf-8") as out:
            out.write("*\n")
    except FileExistsError:
        if ignore.read_text(encoding="utf-8").splitlines()[-1:] != ["*"]:
            raise ValueError("Private notes .gitignore must end with *")
    new_scratch = not scratch.exists()
    for path, headings in [
        (memory, ["Project memory", "Decisions and evidence", "Lessons and pitfalls"]),
        (scratch, ["Task " + task, "Objective and plan\nMission / intended use / constraints / disappointing shortcut:\nFocus:\nReturn to:",
                   "Outcomes", "Milestones\n80/20 first delivery -> next -> later:"
                   "\nStart / 10-minute check / 20-minute delivery target:"
                   "\nVerified result / evidence / diminishing returns / next priority:",
                   "Current bet\nPrediction / smallest test / switch if:",
                   "Attempts and results\nObserved / keep or change / next action:",
                   "Astra suggestions and status", "Verification and next action"]),
    ]:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            with path.open("x", encoding="utf-8") as note:
                note.write("# " + "\n\n## ".join(headings) + "\n")
        except FileExistsError:
            if not path.is_file():
                raise
    if new_scratch:
        from checkpoints import initialize
        initialize(scratch, task)
    return memory, scratch


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("--remaining", action="store_true", help="List open outcomes without editing notes")
    parser.add_argument("--checkpoint", action="store_true", help="Verify evidence and ask amp for the next outcome")
    parser.add_argument("--inspected-now", action="append", default=[], metavar="LABEL")
    parser.add_argument("--policy", type=Path, help="Require a local policy packet at checkpoint")
    args = parser.parse_args()
    if ((args.inspected_now or args.policy) and not args.checkpoint) or (args.remaining and args.checkpoint):
        parser.error("Use --checkpoint separately from --remaining, with optional --inspected-now")
    inputs = Path.cwd(), args.task, notes_base(Path.cwd())
    if args.checkpoint:
        raise SystemExit(remaining(paths(*inputs)[1], args.inspected_now, args.policy))
    if args.remaining:
        raise SystemExit(remaining(paths(*inputs)[1]))
    for note in scaffold(*inputs):
        print(note)
