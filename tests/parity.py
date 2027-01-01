"""Exercise checkout, installation and upgrade without changing the user's home."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path("skills/amp/scripts").resolve()))
from execution import release, digest

skill = Path("skills/amp")
expected = release(skill)
with tempfile.TemporaryDirectory() as tmp:
    for stage in ("checkout", "install", "upgrade"):
        if stage != "checkout":
            subprocess.run([sys.executable, "-B", "tools/install.py", "--home", tmp, "--no-hook",
                            "--binary", sys.argv[1], *(["--upgrade"] if stage == "upgrade" else [])], check=True)
            skill = Path(tmp) / ".agents/skills/amp"
        assert release(skill) == expected
        print(stage, digest(expected), flush=True)
        for test, src in [("local_batch", skill / "scripts"), ("stale_turn", skill / "scripts/thread_guard.py")]:
            subprocess.run([sys.executable, "-B", "tests/"+test+".py", src], check=True)
