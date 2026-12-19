"""Audit archived scores with assertions enabled. No live experiments."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
studies = root / "docs/research"
checks = [
    ("", "tests/archive.py"),
    ("recovery", "score.py"),
    ("recovery", "score.py repeat1"),
    ("recovery", "score.py repeat2"),
    ("r12", "replay.py"),
    ("r34", "replay.py"),
    ("adaptive", "audit.py"),
    ("adaptive", "verify.py"),
    ("adaptive", "check_real.py"),
    ("r56", "replay.py"),
]
for study, command in checks:
    folder = studies / ("2026-12-19-" + study) if study else root
    print(study or "pilot", command, flush=True)
    subprocess.run([sys.executable, "-E", "-B", "-X", "utf8", *command.split()],
                   cwd=folder, check=True)
print("All archived score checks passed.")
