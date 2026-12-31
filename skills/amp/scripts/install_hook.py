"""Register one user-scoped Codex handler and optionally enable hooks."""
import argparse
import json
import hashlib
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import re
from datetime import datetime, timezone


def enable_hooks_feature(home):
    try:
        import tomllib
    except ImportError as error:
        raise ValueError("Enabling Codex hooks requires Python 3.11 or newer") from error
    path = home / "config.toml"
    if path.is_symlink():
        raise ValueError("Refusing linked Codex config")
    original = path.read_bytes() if path.exists() else None
    raw = original or b""
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    text = raw[len(bom):].decode("utf8")
    parsed = tomllib.loads(text)
    features = parsed.get("features", {})
    if not isinstance(features, dict):
        raise ValueError("Codex features must be a table")
    if features.get("hooks") is True:
        return None
    if "hooks" in features and not isinstance(features["hooks"], bool):
        raise ValueError("Codex hooks feature must be a boolean")
    newline = "\r\n" if "\r\n" in text else "\n"
    header = re.search(r"(?m)^[ \t]*\[features\][ \t]*(?:#[^\r\n]*)?(?=\r?$)", text)
    if header:
        start = header.end()
        following = re.search(r"(?m)^[ \t]*\[", text[start:])
        end = start + following.start() if following else len(text)
        block = text[start:end]
        hook = re.search(r"(?m)^([ \t]*hooks[ \t]*=[ \t]*)(true|false)\b", block)
        if hook:
            block = block[:hook.start(2)] + "true" + block[hook.end(2):]
        else:
            block = newline + "hooks = true" + block
        updated = text[:start] + block + text[end:]
    else:
        updated = text + ("" if not text or text.endswith("\n") else newline) + newline + "[features]" + newline + "hooks = true" + newline
    expected = {**parsed, "features": {**features, "hooks": True}}
    if tomllib.loads(updated) != expected:
        raise ValueError("Unsupported Codex config layout; review hooks feature manually")
    data = bom + updated.encode("utf8")
    home.mkdir(parents=True, exist_ok=True)
    archive_root = home.parent / ".amp-backups"
    archive_root.mkdir(parents=True, exist_ok=True)
    archive = Path(tempfile.mkdtemp(prefix="hook-config-", dir=archive_root))
    if original is not None:
        (archive / "config.toml").write_bytes(original)
    (archive / "manifest.json").write_text(json.dumps({
        "original": str(path), "existed": original is not None,
        "sha256": hashlib.sha256(original).hexdigest() if original is not None else None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "reason": "Enable Codex hooks feature",
    }, indent=2), encoding="utf8")
    fd, name = tempfile.mkstemp(prefix=".amp-config-", dir=home)
    temp = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        if (path.read_bytes() if path.exists() else None) != original:
            raise ValueError("Codex config changed during install")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    print("Previous Codex config saved in", archive)
    return archive


def install(home, mode, project_root=None, project_cwds=(), preserve_existing=False, enable_feature=False):
    if preserve_existing and enable_feature:
        hooks_path = home / "hooks.json"
        config_path = home / "config.toml"
        if hooks_path.exists():
            data = json.loads(hooks_path.read_bytes())
            handlers = [handler for groups in data.get("hooks", {}).values()
                        for group in groups for handler in group["hooks"]
                        if "auto_amp.py" in str(handler)]
            if any(re.search(r"--mode\s+all\b", str(handler)) for handler in handlers):
                import tomllib
                config = tomllib.loads(config_path.read_text(encoding="utf8")) if config_path.exists() else {}
                if config.get("features", {}).get("hooks") is not True:
                    raise ValueError("Existing all-project Amp hook would become active. Review its scope before enabling hooks.")
    path = install_handler(home, mode, project_root, project_cwds, preserve_existing)
    if enable_feature:
        enable_hooks_feature(home)
    return path


def install_handler(home, mode, project_root=None, project_cwds=(), preserve_existing=False):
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
    existing = [(event, handler) for event, groups in hooks.items()
                for group in groups for handler in group["hooks"]
                if "auto_amp.py" in str(handler)]
    if preserve_existing and existing:
        if len(existing) != 1 or existing[0][0] != "PostToolUse":
            raise ValueError("Review duplicate or misplaced Amp hooks before installing")
        return path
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
    parser.add_argument("--preserve-existing", action="store_true",
                        help="Keep an existing single Amp hook and its scope unchanged")
    parser.add_argument("--enable-feature", action="store_true",
                        help="Back up and enable Codex's hooks feature without changing trust")
    args = parser.parse_args()
    print(install(Path(os.environ.get("CODEX_HOME", Path.home()/".codex")),
                  args.mode, args.project_root, args.project_cwd, args.preserve_existing, args.enable_feature))
    print("Review the hook in Codex. Host trust settings are unchanged.")
