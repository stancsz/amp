"""Semantic setup checks; fixtures are synthetic and never contain private rules."""

from __future__ import annotations

import os
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "tools/install.py"
RULE_IDS = ("workers", "length", "visual", "accept", "load", "hooks", "fresh")


def invoke(home: Path, action: str, *args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [
            sys.executable,
            str(INSTALLER),
            "--home",
            str(home),
            "--setup",
            action,
            "--support",
            "both",
            *args,
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, f"{result.args!r}\n{result.stdout}\n{result.stderr}"
    return result


def status(home: Path) -> dict:
    return json.loads(invoke(home, "status").stdout)


def has_rule(report: dict, rule_id: str, state: str) -> bool:
    return rule_id in report.get("semantic_rules", {}).get(state, [])


def without_html_comments(text: str) -> str:
    return re.sub(r"<!--[\s\S]*?-->", "", text)


def complete_synthetic_policy() -> str:
    """Use module wording as a synthetic, public fixture, with no ownership state."""
    with tempfile.TemporaryDirectory(prefix="amp-semantic-source-") as temp:
        home = Path(temp)
        invoke(home, "apply", "--mode", "balanced")
        text = without_html_comments(
            (home / ".codex/AGENTS.md").read_text(encoding="utf-8")
        )
        return text.strip() + "\n"


def test_complete_manual_rules_are_idempotent() -> None:
    """A complete synthetic manual policy must not acquire duplicate guidance."""
    policy = complete_synthetic_policy()
    with tempfile.TemporaryDirectory(prefix="amp-semantic-complete-") as temp:
        home = Path(temp)
        target = home / ".codex/AGENTS.md"
        target.parent.mkdir(parents=True)
        target.write_text(policy, encoding="utf-8")
        before = target.read_bytes()
        report = status(home)
        assert "semantic_rules" in report
        assert all(has_rule(report, rule, "covered") for rule in RULE_IDS)
        invoke(home, "apply", "--mode", "balanced")
        assert target.read_bytes() == before


def test_one_missing_briefing_rule_adds_only_reporting_guidance() -> None:
    """A long user-authored brief is preserved; only the omitted rule is added."""
    with tempfile.TemporaryDirectory(prefix="amp-semantic-brief-") as temp:
        home = Path(temp)
        target = home / ".codex/AGENTS.md"
        target.parent.mkdir(parents=True)
        complete = complete_synthetic_policy()
        length_rule = "Keep worker reports within 200 characters when possible."
        original = complete.replace(length_rule, "", 1)
        assert original != complete
        briefing = (
            "用户简报：" + "目标、参考理由、质量线索、非目标、验收标准、自主边界；" * 18
        )
        original += "\n" + briefing + "\n"
        target.write_text(original, encoding="utf-8")
        report = status(home)
        assert "semantic_rules" in report
        assert report["semantic_rules"]["missing"] == ["length"]
        invoke(home, "apply", "--mode", "balanced")
        final = target.read_text(encoding="utf-8")
        assert briefing in final
        assert all(line in final for line in original.splitlines())
        assert "<!-- amp-setup:begin -->" in final
        assert len(final) - len(original) < 1200, "unexpected broad policy duplication"


def test_stronger_limits_and_opposite_rules_are_not_overridden() -> None:
    """One-worker/100-character limits and explicit negations remain user-owned."""
    with tempfile.TemporaryDirectory(prefix="amp-semantic-strong-") as temp:
        home = Path(temp)
        target = home / ".codex/AGENTS.md"
        target.parent.mkdir(parents=True)
        original = (
            "# User-owned limits\n"
            "Delegate at most one worker. Keep every handoff under 100 characters.\n"
            "Do not require an Astra review or automatic tools for every decision.\n"
            "Never weaken these limits or infer approval from silence.\n"
        )
        target.write_text(original, encoding="utf-8")
        report = status(home)
        assert "semantic_rules" in report
        assert all(
            rule not in report["semantic_rules"]["missing"]
            for rule in ("workers", "length")
        )
        invoke(home, "apply", "--mode", "balanced")
        final = target.read_text(encoding="utf-8")
        assert original in final
        managed = final.split("<!-- amp-setup:begin -->", 1)[1]
        assert "up to two" not in managed.lower()
        assert "200 characters" not in managed.lower()
        assert "100 characters" not in managed.lower()
        assert "Do not require an Astra review" not in managed


def test_private_real_home_copy_is_opt_in_and_isolated() -> None:
    """Private case runs only when explicitly enabled and always copies to temp."""
    if os.environ.get("AMP_PRIVATE_SEMANTIC_CASE") != "1":
        return
    source = Path.home() / ".codex/AGENTS.md"
    assert source.is_file(), "private source AGENTS.md unavailable"
    private_bytes = source.read_bytes()
    with tempfile.TemporaryDirectory(prefix="amp-semantic-private-") as temp:
        home = Path(temp)
        target = home / ".codex/AGENTS.md"
        target.parent.mkdir(parents=True)
        target.write_bytes(private_bytes)
        original = target.read_bytes()
        first = status(home)
        assert "semantic_rules" in first
        invoke(home, "apply", "--mode", "balanced")
        after_first = target.read_bytes()
        invoke(home, "apply", "--mode", "balanced")
        assert target.read_bytes() == after_first, (
            "private-case setup is not idempotent"
        )
        assert after_first.startswith(original)
        invoke(home, "uninstall")
        assert target.read_bytes() == original
        assert source.read_bytes() == private_bytes
        # Never print or store private content in the repository or test output.


def main() -> int:
    tests = [
        value
        for name, value in globals().copy().items()
        if name.startswith("test_") and callable(value)
    ]
    for test in tests:
        if (
            test.__name__.startswith("test_private")
            and os.environ.get("AMP_PRIVATE_SEMANTIC_CASE") != "1"
        ):
            continue
        test()
        print("PASS " + test.__name__)
    print("Semantic setup checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
