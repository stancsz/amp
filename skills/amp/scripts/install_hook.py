"""Register one user-scoped Codex handler. Keep trust and feature settings independent."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys


def install(home, mode, projects=(), warlink=None):
    if mode not in ("detect", "selected", "all") or (mode == "selected") != bool(projects):
        raise ValueError("Select projects only with selected mode")
    script = Path(__file__).resolve().with_name("auto_amp.py")
    for name in ("auto_amp.py", "workspace.py", "consult.py"):
        if not script.with_name(name).is_file():
            raise ValueError("Incomplete Amp installation")
    launcher = Path("C:/Windows/py.exe")
    prefix = [str(launcher), f"-{sys.version_info.major}.{sys.version_info.minor}"] if os.name == "nt" and launcher.is_file() else [sys.executable]
    argv = [*prefix, "-I", "-B", str(script), "--mode", mode]
    for directory in projects:
        argv.extend(["--project", str(directory.resolve(strict=True))])
    if warlink:
        argv.extend(["--warlink", str(warlink.resolve(strict=True))])
    if os.name == "nt" and any(any(c in arg for c in '&|<>^%!\r\n"$;()' ) for arg in argv):
        raise ValueError("Unsafe shell metacharacter in installation path")
    command = subprocess.list2cmdline(argv) if os.name == "nt" else shlex.join(argv)
    spec = {"type": "command", "command": command, "timeout": 150}
    path = home/"hooks.json"
    home.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError("Refusing linked hooks file")
    original = path.read_bytes() if path.exists() else None
    data = json.loads(original) if original is not None else {"hooks": {}}
    hooks = data.setdefault("hooks", {})
    for groups in hooks.values():
        for group in groups:
            for handler in group["hooks"]:
                if handler == spec and group in hooks.get("PostToolUse", []):
                    return path
                if "auto_amp.py" in str(handler):
                    raise ValueError("Review the existing Amp hook before changing its scope")
    hooks.setdefault("PostToolUse", []).append({"hooks": [spec]})
    temp = path.with_name(f".amp-hooks-{os.getpid()}.tmp")
    with temp.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    try:
        if (path.read_bytes() if path.exists() else None) != original:
            raise ValueError("Hooks changed during install")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["detect", "selected", "all"], default="detect")
    parser.add_argument("--project", action="append", type=Path, default=[])
    parser.add_argument("--warlink", type=Path, help="Optional root for Warlink-specific observations")
    args = parser.parse_args()
    print(install(Path(os.environ.get("CODEX_HOME", Path.home()/".codex")), args.mode, args.project, args.warlink))
    print("Review the hook in Codex. Global feature and trust settings are unchanged.")
