"""Create a private amp workspace without replacing existing notes."""
import argparse
import hashlib
import os
from pathlib import Path
import re


def paths(project, task, base):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", task):
        raise ValueError("Use a lowercase task slug of up to 80 characters")
    project = project.resolve(strict=True)
    key = os.path.normcase(str(project)).encode("utf-8")
    root = base / hashlib.sha256(key).hexdigest()[:20]
    scratch = root / "tasks" / task / "SCRATCH.md"
    return root / "MEMORY.md", scratch


def remaining(scratch):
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
    for row in rows:
        match = re.fullmatch(r"- \[([ xX])\] (.+)", row)
        if not match or not match[2].partition("|")[0].strip():
            print("Invalid outcome:", row)
            status = 2
        elif match[1] == " ":
            print(row)
            status = max(status, 1)
        elif not match[2].partition("|")[2].strip():
            print("Missing evidence:", row)
            status = 2
    if not status:
        print("All listed outcomes marked. Check evidence against the original request.")
    return status


def scaffold(project, task, base):
    memory, scratch = paths(project, task, base)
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
    return memory, scratch


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("--remaining", action="store_true", help="List open outcomes without editing notes")
    args = parser.parse_args()
    inputs = Path.cwd(), args.task, Path.home() / ".codex" / "project-notes"
    if args.remaining:
        raise SystemExit(remaining(paths(*inputs)[1]))
    for note in scaffold(*inputs):
        print(note)
