"""Isolated-home regression checks for tools/install.py Codex setup."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "tools/install.py"


def run(
    home: Path, action: str, *options: str, ok: bool = True
) -> subprocess.CompletedProcess:
    command = [
        sys.executable,
        str(INSTALLER),
        "--home",
        str(home),
        "--setup",
        action,
        "--support",
        "both",
        *options,
    ]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    if ok and result.returncode:
        raise AssertionError(
            f"{command!r}\nstdout={result.stdout}\nstderr={result.stderr}"
        )
    if not ok and not result.returncode:
        raise AssertionError(f"expected refusal: {command!r}\n{result.stdout}")
    return result


def managed(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    start = text.index("<!-- amp-setup:begin -->")
    end = text.index("<!-- amp-setup:end -->", start) + len("<!-- amp-setup:end -->")
    return text[start:end]


def test_preview_is_read_only_and_apply_preserves_user_content() -> None:
    with tempfile.TemporaryDirectory(prefix="amp-setup-home-") as temp:
        home = Path(temp)
        target = home / ".codex/AGENTS.md"
        target.parent.mkdir(parents=True)
        original = "# User rules\n\nKeep this paragraph.\n"
        target.write_text(original, encoding="utf-8")
        result = run(home, "preview", "--mode", "solo")
        assert "project-memory" in result.stdout
        assert target.read_text(encoding="utf-8") == original
        run(home, "apply", "--mode", "solo")
        final = target.read_text(encoding="utf-8")
        assert final.startswith(original.rstrip())
        assert "<!-- amp-setup:begin -->" in final
        assert "project-memory" in managed(target)


def test_apply_is_idempotent_and_mode_switch_removes_conflicting_policy() -> None:
    with tempfile.TemporaryDirectory(prefix="amp-setup-home-") as temp:
        home = Path(temp)
        target = home / ".codex/AGENTS.md"
        run(home, "apply", "--mode", "balanced")
        first = target.read_bytes()
        run(home, "apply", "--mode", "balanced")
        assert target.read_bytes() == first
        run(home, "apply", "--mode", "solo")
        assert "astra-review" not in managed(target) and "solo" in managed(target)
        assert "project-memory" in managed(target)


def test_uninstall_and_rollback_restore_exact_prior_file() -> None:
    with tempfile.TemporaryDirectory(prefix="amp-setup-home-") as temp:
        home = Path(temp)
        target = home / ".codex/AGENTS.md"
        target.parent.mkdir(parents=True)
        original = "# Keep this exactly\nuser-authored text\n"
        target.write_text(original, encoding="utf-8")
        run(home, "apply", "--mode", "balanced")
        changed = target.read_bytes()
        assert changed != original.encode()
        backups = list((home / ".codex/setup-backups").glob("*/AGENTS.md"))
        assert backups and backups[-1].read_text(encoding="utf-8") == original
        run(home, "rollback")
        assert target.read_text(encoding="utf-8") == original
        run(home, "apply", "--mode", "balanced")
        run(home, "uninstall")
        assert target.read_text(encoding="utf-8") == original


def test_status_reports_capabilities_without_echoing_config_values() -> None:
    with tempfile.TemporaryDirectory(prefix="amp-setup-home-") as temp:
        home = Path(temp)
        codex = home / ".codex"
        codex.mkdir()
        secretish = "SENSITIVE_TEST_SENTINEL"
        (codex / "config.toml").write_text(
            f'model = "{secretish}"\nmodel_auto_compact_token_limit = 160000\n'
            "model_post_turn_compact_threshold_percent = 50\n",
            encoding="utf-8",
        )
        result = run(home, "status")
        assert secretish not in result.stdout
        data = json.loads(result.stdout)
        assert data["model_auto_compact_token_limit"]["present"]
        assert data["model_post_turn_compact_threshold_percent"]["present"]


def test_conflicting_markers_refuse_without_modifying_content() -> None:
    with tempfile.TemporaryDirectory(prefix="amp-setup-home-") as temp:
        home = Path(temp)
        target = home / ".codex/AGENTS.md"
        target.parent.mkdir(parents=True)
        original = "# Existing\n<!-- amp-setup:begin -->\nbroken block\n"
        target.write_text(original, encoding="utf-8")
        run(home, "apply", "--mode", "balanced", ok=False)
        assert target.read_text(encoding="utf-8") == original


def test_context_preservation_and_partial_support():
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        path = home / ".codex/config.toml"
        path.parent.mkdir()
        raw = b'model_auto_compact_token_limit = 88000\r\n[other]\r\nkey = "PRIVATE"'
        path.write_bytes(raw)
        result = run(home, "apply")
        assert "PRIVATE" not in result.stdout
        assert path.read_bytes().endswith(raw)
        assert b"160000" not in path.read_bytes()
        assert b"percent = 50" in path.read_bytes()
        run(home, "uninstall")
        assert path.read_bytes() == raw
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        path = home / ".codex/config.toml"
        for _ in range(2):
            run(home, "apply", "--support", "tokens")
        assert path.read_bytes().count(b"160000") == 1
        assert b"percent" not in path.read_bytes()
        path.write_bytes(path.read_bytes().replace(b"160000", b"70000"))
        for action in ("apply", "uninstall", "rollback"):
            run(home, action, ok=False)
        assert b"70000" in path.read_bytes()


def test_guided_default_cancel():
    with tempfile.TemporaryDirectory() as temp:
        cmd = [
            sys.executable,
            str(INSTALLER),
            "--home",
            temp,
            "--setup",
            "guided",
            "--support",
            "both",
        ]
        result = subprocess.run(
            cmd, text=True, input="\n" * 5, capture_output=True, check=True
        )
        assert "160000" in result.stdout and not (Path(temp) / ".codex").exists()


def main() -> int:
    tests = [
        value
        for name, value in globals().copy().items()
        if name.startswith("test_") and callable(value)
    ]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")
    print(f"{len(tests)} isolated Codex setup tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
