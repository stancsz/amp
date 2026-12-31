"""Test global Stop registration only inside a temporary Codex home."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "skills/amp/scripts/install_stop.py"
spec = importlib.util.spec_from_file_location("install_stop", MODULE_PATH)
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)

with patch.object(installer, "os", SimpleNamespace(name="nt")), \
     patch.object(installer, "sys", SimpleNamespace(version_info=SimpleNamespace(major=3, minor=13),
                                                   executable="python")), \
     patch.object(Path, "is_file", return_value=True):
    command = installer._command(Path("C:/skills/range_stop.py"))
    assert "-3.13" in command and "-3.14" not in command


with tempfile.TemporaryDirectory(prefix="amp-stop-install-") as temp:
    home = Path(temp) / "isolated user" / ".codex"
    home.mkdir(parents=True)
    config = home / "config.toml"
    config_bytes = b'[projects."C:/trusted"]\ntrust_level = "trusted"\n\n[features]\nhooks = true\n'
    config.write_bytes(config_bytes)
    hooks_path = home / "hooks.json"
    existing = {
        "hooks": {
            "Stop": [{"matcher": "never match", "hooks": [
                {"type": "command", "command": "C:/existing/stop.py", "timeout": 3}
            ]}],
            "PostToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": "C:/existing/post.py", "timeout": 7}
            ]}],
        }
    }
    hooks_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf8")
    first = installer.install(home)
    assert first == hooks_path
    installed = json.loads(hooks_path.read_text(encoding="utf8"))
    assert installed["hooks"]["PostToolUse"] == existing["hooks"]["PostToolUse"]
    stop_groups = installed["hooks"]["Stop"]
    assert stop_groups[0] == existing["hooks"]["Stop"][0]
    stop_entry, = [group for group in stop_groups if "range_stop.py" in json.dumps(group)]
    handler, = stop_entry["hooks"]
    assert set(handler) == {"type", "command", "timeout", "statusMessage"}
    assert handler["statusMessage"] == "AMP Stop"
    assert handler["type"] == "command" and handler["timeout"] == 10
    assert "range_stop.py" in handler["command"]
    assert "-I" in handler["command"] and "-B" in handler["command"]
    if os.name == "nt":
        assert "py.exe" in handler["command"] and f"-{sys.version_info.major}.{sys.version_info.minor}" in handler["command"]
    hook_spec = importlib.util.spec_from_file_location("install_hook", MODULE_PATH.with_name("install_hook.py"))
    hook_installer = importlib.util.module_from_spec(hook_spec)
    hook_spec.loader.exec_module(hook_installer)
    other_home = Path(temp) / "main-installer" / ".codex"
    main_path = hook_installer.install_handler(other_home, "detect")
    main_stop, = json.loads(main_path.read_bytes())["hooks"]["Stop"][0]["hooks"]
    assert main_stop == handler
    before_repeat = hooks_path.read_bytes()
    installer.install(home)
    assert hooks_path.read_bytes() == before_repeat
    assert config.read_bytes() == config_bytes

    # Upgrade only the exact unlabeled legacy handler in place.
    legacy = json.loads(before_repeat)
    legacy["hooks"]["Stop"][-1]["hooks"][0].pop("statusMessage")
    hooks_path.write_text(json.dumps(legacy), encoding="utf8")
    installer.install(home)
    assert json.loads(hooks_path.read_bytes()) == installed
    upgraded_bytes = hooks_path.read_bytes()
    installer.install(home)
    assert hooks_path.read_bytes() == upgraded_bytes
    for conflict in ("metadata", "duplicate"):
        broken = json.loads(upgraded_bytes)
        group = broken["hooks"]["Stop"][-1]
        if conflict == "metadata":
            group["hooks"][0]["statusMessage"] = "Custom label"
        else:
            broken["hooks"]["Stop"].append(group)
        hooks_path.write_text(json.dumps(broken), encoding="utf8")
        before = hooks_path.read_bytes()
        try:
            installer.install(home)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{conflict} conflict was not rejected")
        assert hooks_path.read_bytes() == before

    # Refuse a differently scoped or configured registration of the same script.
    hooks_path.write_text(json.dumps({"hooks": {"PostToolUse": [{"hooks": [
        {"type": "command", "command": "py -3.14 -I -B range_stop.py", "timeout": 10}
    ]}]}}), encoding="utf8")
    try:
        installer.install(home)
    except ValueError as error:
        assert "Review the existing scoped Stop handler" in str(error)
    else:
        raise AssertionError("conflicting registration was not rejected")

    # Simulate another writer changing hooks.json between read and atomic replace.
    hooks_path.write_text(json.dumps(existing), encoding="utf8")
    real_read_bytes = Path.read_bytes
    reads = 0

    def raced_read_bytes(path):
        global reads
        result = real_read_bytes(path)
        if path == hooks_path:
            reads += 1
            if reads == 2:
                hooks_path.write_bytes(b'{"hooks":{}}')
                return real_read_bytes(path)
        return result

    with patch.object(Path, "read_bytes", raced_read_bytes):
        try:
            installer.install(home)
        except ValueError as error:
            assert str(error) == "Hooks changed during install"
        else:
            raise AssertionError("concurrent hook change was overwritten")
    assert not list(home.glob(".amp-stop-hooks-*.tmp"))
    assert hooks_path.read_bytes() == b'{"hooks":{}}'
    assert config.read_bytes() == config_bytes

print("Isolated Stop registration, preservation, idempotence, conflict and race checks passed.")
