"""Test global Stop registration only inside a temporary Codex home."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "skills/amp/scripts/install_stop.py"
spec = importlib.util.spec_from_file_location("install_stop", MODULE_PATH)
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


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
        assert "py.exe" in handler["command"] and "-3.14" in handler["command"]
    before_repeat = hooks_path.read_bytes()
    installer.install(home)
    assert hooks_path.read_bytes() == before_repeat
    assert config.read_bytes() == config_bytes

    # Preserve a previously trusted, unlabeled legacy handler byte-for-byte.
    legacy = json.loads(before_repeat)
    legacy["hooks"]["Stop"][-1]["hooks"][0].pop("statusMessage")
    hooks_path.write_text(json.dumps(legacy), encoding="utf8")
    legacy_bytes = hooks_path.read_bytes()
    installer.install(home)
    assert hooks_path.read_bytes() == legacy_bytes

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
