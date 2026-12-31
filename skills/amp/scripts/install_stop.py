"""Register the sibling scoped Stop handler with Codex's global Stop hook."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys


def _command(script: Path) -> str:
    launcher = Path("C:/Windows/py.exe")
    argv = ([str(launcher), f"-{sys.version_info.major}.{sys.version_info.minor}"] if os.name == "nt" and launcher.is_file()
            else [sys.executable])
    argv.extend(["-I", "-B", str(script)])
    if os.name == "nt" and any(any(c in arg for c in '&|<>^%!\r\n"$;()') for arg in argv):
        raise ValueError("Unsafe shell metacharacter in handler path")
    return subprocess.list2cmdline(argv) if os.name == "nt" else shlex.join(argv)


def install(home: Path) -> Path:
    """Append an explicit, idempotent Stop handler without changing other hooks."""
    script = Path(__file__).resolve().with_name("range_stop.py")
    if not script.is_file():
        raise ValueError("Missing sibling scoped Stop handler")
    spec = {"type": "command", "command": _command(script), "timeout": 10, "statusMessage": "AMP Stop"}
    path = Path(home) / "hooks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError("Refusing linked hooks file")
    original = path.read_bytes() if path.exists() else None
    if original is None:
        data = {"hooks": {}}
    else:
        try:
            data = json.loads(original)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("Existing hooks file is not valid JSON") from error
    if not isinstance(data, dict) or not isinstance(data.get("hooks", {}), dict):
        raise ValueError("Existing hooks file has an unsupported structure")
    hooks = data.setdefault("hooks", {})
    found_exact_stop = False
    for event, groups in hooks.items():
        if not isinstance(groups, list):
            raise ValueError(f"Existing {event} hooks are not a list")
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                raise ValueError(f"Existing {event} hook group is malformed")
            for handler in group["hooks"]:
                if not isinstance(handler, dict):
                    raise ValueError(f"Existing {event} handler is malformed")
                command = str(handler.get("command", ""))
                if "range_stop.py" in command:
                    legacy = {key: value for key, value in spec.items() if key != "statusMessage"}
                    if (event == "Stop" and not group.get("matcher") and not found_exact_stop
                            and handler in (spec, legacy)):
                        found_exact_stop = True
                        handler["statusMessage"] = "AMP Stop"
                    else:
                        raise ValueError("Review the existing scoped Stop handler before changing it")
    if found_exact_stop and json.loads(original) == data:
        return path

    if not found_exact_stop:
        hooks.setdefault("Stop", []).append({"hooks": [spec]})
    if original is not None:
        import tempfile
        backups = path.parent.parent / ".amp-backups"
        backups.mkdir(parents=True, exist_ok=True)
        archive = Path(tempfile.mkdtemp(prefix="hooks-", dir=backups))
        (archive / "hooks.json").write_bytes(original)
    temp = path.with_name(f".amp-stop-hooks-{os.getpid()}.tmp")
    with temp.open("x", encoding="utf8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    try:
        if (path.read_bytes() if path.exists() else None) != original:
            raise ValueError("Hooks changed during install")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


if __name__ == "__main__":
    target = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    print(install(target))
    print("Review the registered Stop hook in Codex. Trust and other settings are unchanged.")
