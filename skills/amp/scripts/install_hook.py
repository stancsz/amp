"""Register one user-scoped Codex handler. Keep trust and feature settings independent."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys


def install(home, mode, project_root=None, project_cwds=()):
    if mode not in ("detect", "selected", "all") or (mode == "selected") != (project_root is not None):
        raise ValueError("Selected mode requires one explicit project root")
    if project_root is not None and not Path(project_root).is_absolute():
        raise ValueError("Project root must be an absolute path")
    if any(not Path(value).is_absolute() for value in project_cwds):
        raise ValueError("Each project cwd must be an absolute path")
    root = Path(project_root).resolve(strict=True) if project_root is not None else None
    if root is not None and not root.is_dir():
        raise ValueError("Project root must be a directory")
    if project_cwds and root is None:
        raise ValueError("Project cwd paths require an explicit project root")
    nested = [Path(value).resolve(strict=True) for value in project_cwds]
    if any(not path.is_dir() or path == root or not path.is_relative_to(root) for path in nested):
        raise ValueError("Each project cwd must be an exact nested directory under the project root")
    script = Path(__file__).resolve().with_name("auto_amp.py")
    for name in ("auto_amp.py", "workspace.py", "consult.py"):
        if not script.with_name(name).is_file():
            raise ValueError("Incomplete Amp installation")
    launcher = Path("C:/Windows/py.exe")
    prefix = [str(launcher), f"-{sys.version_info.major}.{sys.version_info.minor}"] if os.name == "nt" and launcher.is_file() else [sys.executable]
    argv = [*prefix, "-I", "-B", str(script), "--mode", mode]
    if root is not None:
        argv.extend(["--project-root", str(root)])
    for directory in nested:
        argv.extend(["--project-cwd", str(directory)])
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
    parser.add_argument("--project-root", type=Path)
    parser.add_argument("--project-cwd", action="append", type=Path, default=[])
    args = parser.parse_args()
    print(install(Path(os.environ.get("CODEX_HOME", Path.home()/".codex")),
                  args.mode, args.project_root, args.project_cwd))
    print("Review the hook in Codex. Global feature and trust settings are unchanged.")
