"""Create a private amp workspace without replacing existing notes."""
import argparse
import hashlib
import os
from pathlib import Path
import re


def scaffold(project, task, base):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", task):
        raise ValueError("Use a lowercase task slug of up to 80 characters")
    project = project.resolve(strict=True)
    key = os.path.normcase(str(project)).encode("utf-8")
    root = base / hashlib.sha256(key).hexdigest()[:20]
    scratch = root / "tasks" / task / "SCRATCH.md"
    for path, headings in [
        (root / "MEMORY.md", ["Project memory", "Decisions and evidence", "Lessons and pitfalls"]),
        (scratch, ["Task " + task, "Objective and plan", "Attempts and results",
                   "Astra suggestions and status", "Verification and next action"]),
    ]:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            with path.open("x", encoding="utf-8") as note:
                note.write("# " + "\n\n## ".join(headings) + "\n")
        except FileExistsError:
            if not path.is_file():
                raise
    return root / "MEMORY.md", scratch


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    args = parser.parse_args()
    for note in scaffold(Path.cwd(), args.task, Path.home() / ".codex" / "project-notes"):
        print(note)
