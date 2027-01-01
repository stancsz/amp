"""Install, upgrade and restore outside the real home."""
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import importlib.util
import runpy
import shutil
import shlex
import tomllib
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
exe = "amp.exe" if os.name == "nt" else "amp"
binary = Path(os.environ.get("AMP_BIN") or root / "target/debug" / exe).resolve()


def check_default_install(home):
    """Check actual installed paths, labels and feature settings after the CLI runs."""
    skill = home / ".agents/skills/amp"
    assert set((home / ".agents").rglob("SKILL.md")) == {skill / "SKILL.md"}
    for guide in ("SKILL.md", "delegation.md", "journal.md"):
        assert (skill / guide).read_bytes() == (root / "skills/amp" / guide).read_bytes()
    hooks_path = home / ".codex/hooks.json"
    config_path = home / ".codex/config.toml"
    hooks = json.loads(hooks_path.read_bytes())["hooks"]
    expected = {
        "SessionStart": "thread_guard.py", "UserPromptSubmit": "thread_guard.py",
        "SubagentStart": "thread_guard.py", "PreToolUse": "thread_guard.py",
        "PostToolUse": "auto_amp.py", "Stop": "range_stop.py",
    }
    assert set(hooks) == set(expected), hooks
    launcher = Path("C:/Windows/py.exe")
    prefix = ([str(launcher), f"-{sys.version_info.major}.{sys.version_info.minor}"]
              if os.name == "nt" and launcher.is_file() else [sys.executable])
    assert Path(prefix[0]).is_file()
    for event, name in expected.items():
        group, = hooks[event]
        assert not group.get("matcher"), (event, group)
        handler, = group["hooks"]
        script = skill / "scripts" / name
        assert script.is_file(), script
        argv = [*prefix, "-I", "-B", str(script)]
        if event == "PostToolUse":
            argv.extend(["--mode", "detect"])
        command = subprocess.list2cmdline(argv) if os.name == "nt" else shlex.join(argv)
        assert handler["type"] == "command" and handler["command"] == command, (event, handler)
        assert handler["statusMessage"] == "AMP " + event, (event, handler)
    assert tomllib.loads(config_path.read_text(encoding="utf8"))["features"]["hooks"] is True
    runpy.run_path(str(root / "tests/skill_cli.py"))["examples"](home)
    return hooks_path.read_bytes(), config_path.read_bytes()


def python_version_preflight():
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp) / "unmodified-home"
        argv = ["install.py", "--home", str(home), "--binary", str(binary)]
        with patch.object(sys, "argv", argv), patch.object(sys, "version_info", (3, 10, 0)):
            try:
                runpy.run_path(str(root / "tools/install.py"), run_name="__main__")
            except SystemExit as error:
                assert error.code == 2
            else:
                raise AssertionError("Default hooks accepted Python 3.10")
        assert not home.exists()


def provider_fixtures():
    spec = importlib.util.spec_from_file_location("amp_installer", root / "tools/install.py")
    installer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(installer)
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp).resolve()
        home = base / "home"
        bundle = base / "bundle"
        bundle.mkdir()
        (bundle / "SKILL.md").write_text("name: amp\n", encoding="utf8")
        full = base / "full"
        full.write_text("full")
        providers = ["Codex", "OpenRouter", "Ollama", "OpenAI API"]
        for provider in providers:
            (base / ("without-" + provider.replace(" ", "-"))).write_text(provider)
        (base / "unknown").write_text("unknown")

        def help_output(command, **kwargs):
            binary, *args = command
            if args == ["--version"]:
                return "amp fixture"
            if args == ["help", "task", "append"]:
                raise subprocess.CalledProcessError(2, command)
            if args == ["run", "--help"]:
                label = Path(binary).read_text()
                if label == "unknown":
                    return "Unrecognized help format"
                return "\n".join(f"{p} provider: {'disabled' if p == label else 'enabled'}." for p in providers)
            raise AssertionError(args)

        with patch.object(installer.subprocess, "check_output", side_effect=help_output), \
             patch.object(installer.subprocess, "run"):
            installer.install(home, full, bundle, False)
            installed = home / ".cargo/bin" / exe
            skill = home / ".agents/skills/amp"
            notes = home / ".codex/project-notes/example"
            sentinels = [
                home / ".amp/telemetry.jsonl",
                notes / "MEMORY.md",
                notes / "tasks/demo/consultation.01-123.jsonl",
            ]
            for path in sentinels:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"preserve original evidence\n")

            def check_sentinels():
                assert all(path.read_bytes() == b"preserve original evidence\n" for path in sentinels)

            for provider in providers:
                candidate = base / ("without-" + provider.replace(" ", "-"))
                before = set((home / ".amp-backups").iterdir())
                try:
                    installer.install(home, candidate, bundle, True)
                except ValueError as error:
                    assert provider.lower() in str(error).lower(), error
                else:
                    raise AssertionError(f"upgrade dropped {provider}")
                assert installed.read_text() == "full"
                assert (skill / "SKILL.md").read_text() == "name: amp\n"
                assert set((home / ".amp-backups").iterdir()) == before
                check_sentinels()
            try:
                installer.install(home, base / "unknown", bundle, True)
            except ValueError as error:
                assert "capabilities" in str(error), error
            else:
                raise AssertionError("upgrade accepted unknown capabilities")

            # A stale development binary can report the same version and providers.
            guide = bundle / "journal.md"
            guide.write_text("amp swarm attention")
            before = set((home / ".amp-backups").iterdir())
            try:
                installer.install(home, full, bundle, True)
            except ValueError as error:
                assert "task append" in str(error), error
            else:
                raise AssertionError("accepted a binary missing nested help")
            assert set((home / ".amp-backups").iterdir()) == before
            assert not (skill / guide.name).exists()
            guide.unlink()

            # Exercise the actual restore CLI with a trusted older backup.
            backup = home / ".amp-backups/older"
            backup.mkdir()
            shutil.copy2(base / "without-Codex", backup / exe)
            shutil.copytree(bundle, backup / "amp-skill")
            before = set((home / ".amp-backups").iterdir())
            with patch.object(sys, "argv", ["install.py", "--home", str(home), "--restore", str(backup)]):
                try:
                    runpy.run_path(str(root / "tools/install.py"), run_name="__main__")
                except ValueError as error:
                    assert "codex" in str(error).lower(), error
                else:
                    raise AssertionError("restore dropped Codex")
            assert installed.read_text() == "full"
            assert (skill / "SKILL.md").read_text() == "name: amp\n"
            assert set((home / ".amp-backups").iterdir()) == before
            check_sentinels()
            # Model the former four-file skill without shipping a second copy.
            sibling = skill.parent / "amp-swarm"
            (sibling / "references").mkdir(parents=True)
            manifest = {"references": None}
            for name in ("SKILL.md", "journal.md", "watch.md", "references/heartbeat.md"):
                path = sibling / name
                path.write_bytes(b"name: amp-swarm\n" if name == "SKILL.md" else name.encode())
                manifest[name] = installer.digest(path)
            assert manifest.keys() == installer.SWARM_BUNDLE.keys()
            (sibling / "SKILL.md").write_bytes(b"name: amp-swarm\r\n")
            original = installer.files(skill.parent)
            with patch.object(installer, "SWARM_BUNDLE", manifest):
                with patch.object(installer.subprocess, "run", side_effect=OSError("post-install check")):
                    try:
                        installer.install(home, full, bundle, True)
                    except OSError as error:
                        assert str(error) == "post-install check"
                    else:
                        raise AssertionError("missed failed upgrade")
                assert installer.files(skill.parent) == original
                saved = installer.install(home, full, bundle, True)
                assert not sibling.exists()
                check_sentinels()
                installer.install(home, saved / exe, saved / "amp-skill", True,
                                  restoring=True, swarm=saved / "amp-swarm")
                assert installer.files(skill.parent) == original
            assert installed.read_text() == "full"
            check_sentinels()


python_version_preflight()
provider_fixtures()
if "--provider-fixtures" in sys.argv:
    print("Provider fixtures passed.")
    sys.exit(0)

with tempfile.TemporaryDirectory() as temp:
    home = Path(temp).resolve()
    cmd = [sys.executable, str(root / "tools/install.py"), "--home", str(home)]
    fresh = cmd + ["--binary", str(binary)]
    subprocess.run(fresh, check=True)
    default_hook_state = check_default_install(home)
    skill = home / ".agents/skills/amp"
    installed = home / ".cargo/bin" / exe
    # The installed pair must include the active guidance and every enforcement path.
    spec = importlib.util.spec_from_file_location("checkpoint_installer", root / "tools/install.py")
    installer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(installer)
    installer.check_checkpoint_bundle(skill)
    with tempfile.TemporaryDirectory() as fixture:
        candidate = Path(fixture) / "candidate"
        shutil.copytree(skill, candidate)
        entry = candidate / "SKILL.md"
        original = entry.read_text(encoding="utf8")
        entry.write_text(original.replace(installer.CHECKPOINT_HEADING, "## Disabled"), encoding="utf8")
        try:
            installer.check_checkpoint_bundle(candidate, skill)
        except ValueError as error:
            assert "remove proactive" in str(error)
        else:
            raise AssertionError("Upgrade removed checkpoint guidance")
        entry.write_text(original, encoding="utf8")
        for relative in ("references/checkpoints.md", "scripts/checkpoints.py", "scripts/consult.py",
                         "scripts/auto_amp.py", "scripts/workspace.py", "scripts/delivery_gate.py"):
            path = candidate / relative
            data = path.read_bytes()
            path.unlink()
            try:
                installer.check_checkpoint_bundle(candidate, skill)
            except ValueError as error:
                assert relative in str(error), error
            else:
                raise AssertionError(f"Upgrade removed {relative}")
            path.write_bytes(data)
        # An explicit trusted restore may return to a pre-checkpoint pair.
        restore_home = Path(fixture) / "restore-home"
        installer.install(restore_home, binary, skill, False)
        old = restore_home / ".amp-backups" / "trusted-old"
        (old / "amp-skill").mkdir(parents=True)
        (old / "amp-skill/SKILL.md").write_text("name: amp\n", encoding="utf8")
        shutil.copy2(binary, old / exe)
        subprocess.run([sys.executable, str(root / "tools/install.py"), "--home", str(restore_home),
                        "--restore", str(old)], check=True)
        assert (restore_home / ".agents/skills/amp/SKILL.md").read_text(encoding="utf8") == "name: amp\n"
    assert installed.read_bytes() == binary.read_bytes()
    assert not (skill.parent / "amp-swarm").exists()
    assert all((skill/"scripts"/name).is_file() for name in ("auto_amp.py", "install_hook.py", "consult.py"))
    assert (skill / "references/watch.md").read_bytes() == (root / "skills/amp/references/watch.md").read_bytes()
    assert (skill / "SKILL.md").read_text(encoding="utf8").count("(references/watch.md)") == 1
    events = json.loads((home/".codex/hooks.json").read_text(encoding="utf8"))["hooks"]
    assert set(events) == {"SessionStart", "UserPromptSubmit", "SubagentStart", "PreToolUse", "PostToolUse", "Stop"}
    assert (skill/"scripts/thread_guard.py").is_file()
    default_hooks = events["PostToolUse"]
    assert len(default_hooks) == 1
    assert "--mode detect" in default_hooks[0]["hooks"][0]["command"]
    swarm_guide = skill / "delegation.md"
    assert not (skill / "references/swarm.md").exists()
    assert swarm_guide.is_file()
    assert "swarm_runtime.py" not in (skill / "SKILL.md").read_text(encoding="utf8")
    assert "amp swarm attention" in swarm_guide.read_text(encoding="utf8")
    help_text = subprocess.check_output([str(installed), "help", "swarm"], text=True)
    assert "org" in help_text and "leases" in help_text
    project = home / "swarm-project"
    project.mkdir()
    def swarm(verb, data):
        return json.loads(subprocess.check_output(
            [str(installed), "swarm", verb, str(project), json.dumps(data)], text=True))
    initial = swarm("init", {"request_id": "init", "project": "smoke", "orchestrator": "orch",
                             "grant": {"actions": ["*"], "models": ["luna"], "max_agents": 2, "budget": 5}})
    assert initial["status"] == "ok"
    assert swarm("org", {})["result"]["orchestrator"] == "orch"

    workspace = [sys.executable, str(skill / "scripts/workspace.py")]
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))

    def notes(project, task):
        output = subprocess.check_output(workspace + [task], cwd=project, env=env, text=True)
        memory, scratch = map(Path, output.splitlines())
        assert memory.is_relative_to(project / ".amp/private-notes")
        assert scratch == memory.parent / "tasks" / task / "SCRATCH.md"
        return memory, scratch

    memory, scratch = notes(home, "first")
    assert memory.name == "MEMORY.md" and "Objective" in scratch.read_text()
    for prompt in ("Mission", "Focus:", "Return to:", "80/20", "10-minute", "20-minute", "Current bet"):
        assert prompt in scratch.read_text(encoding="utf8"), prompt
    assert "](workspace.md)" in (skill / "SKILL.md").read_text(encoding="utf8")
    assert "Use persistent files for continuity" in (skill / "workspace.md").read_text(encoding="utf8")

    # Exercise legacy outcome handling independently of checkpoint auditing.
    assert (scratch.parent / "checkpoints.jsonl").is_file()
    (scratch.parent / "checkpoints.jsonl").unlink()
    scratch.write_text(scratch.read_text(encoding="utf8").replace("<!-- amp-checkpoints: first -->", ""), encoding="utf8")

    def remaining(code, expected):
        result = subprocess.run(workspace + ["first", "--remaining"], cwd=home,
                                env=env, text=True, capture_output=True)
        assert result.returncode == code and expected in result.stdout, result

    remaining(2, "No outcomes")
    plan = scratch.read_text().replace("## Outcomes", """## Outcomes
- [x] CSV opens | reopened v1
- [ ] PDF opens
""") + "\n- [ ] unrelated suggestion\n"
    scratch.write_text(plan)
    notes(home, "first")
    remaining(1, "PDF opens")
    assert scratch.read_text() == plan
    scratch.write_text(plan.replace("[ ] PDF opens", "[x] PDF opens"))
    remaining(2, "Missing evidence")
    scratch.write_text(plan.replace("[ ] PDF opens", "[x] PDF opens | reopened v2"))
    remaining(0, "Check evidence")
    scratch.write_text(plan.replace("[x] CSV opens | reopened v1", "[ ] CSV opens"))
    remaining(1, "CSV opens")
    memory.write_text("verified lesson")
    scratch.write_text("next check")
    assert notes(home, "first") == (memory, scratch)
    assert notes(home, "second")[0] == memory
    assert notes(skill, "first")[0] != memory
    assert memory.read_text() == "verified lesson" and scratch.read_text() == "next check"
    assert (home / ".codex/hooks.json").is_file()
    assert "hooks = true" in (home / ".codex/config.toml").read_text(encoding="utf8")
    assert subprocess.run(workspace + ["../escape"], env=env, capture_output=True).returncode
    assert subprocess.run(fresh, capture_output=True).returncode != 0
    (skill / "local-marker").write_text("old", encoding="utf8")
    previous = set((home / ".amp-backups").iterdir())
    subprocess.run(fresh + ["--upgrade"], check=True)
    assert check_default_install(home) == default_hook_state
    backup, = set((home / ".amp-backups").iterdir()) - previous
    assert not (skill / "local-marker").exists()
    assert not (skill.parent / "amp-swarm").exists()
    assert not list((skill / "scripts").glob("swarm_*.py"))
    assert "$amp-swarm" not in (skill / "SKILL.md").read_text(encoding="utf8")
    subprocess.run(cmd + ["--restore", str(backup)], check=True)
    assert (skill / "local-marker").read_text() == "old"
    assert installed.read_bytes() == binary.read_bytes()
    help_text = subprocess.check_output([installed, "task", "--help"], cwd=home, text=True)
    example = [line for line in help_text.splitlines() if line.startswith("{")]
    assert len(example) == 7
    for seq, line in enumerate(example, 1):
        subprocess.run([installed, "task", "append", "example.jsonl", "--request", "-"],
                       cwd=home, input=line.encode(), check=True, stdout=subprocess.DEVNULL)
        if seq in (5, 7):
            state = json.loads(subprocess.check_output([installed, "task", "show", "example.jsonl"], cwd=home))
            assert state["consultation"]["allowance"] == "reserved"
            assert state["advice"]["check"]["status"] == ("pending" if seq == 5 else "verified")
            assert state["next"] == (dict(outcome="export", check="file.opens=yes", version=2)
                                     if seq == 5 else dict(final_review=True))
    # Explicit registration survives upgrade and restore without enabling features or trust.
    other = home/"another home"
    setup = [sys.executable, str(root/"tools/install.py"), "--home", str(other),
             "--binary", str(binary), "--hook-mode", "detect"]
    subprocess.run(setup, check=True)
    hooks = other/".codex/hooks.json"
    first = hooks.read_bytes()
    handler, = json.loads(first)["hooks"]["PostToolUse"]
    assert "--mode detect" in handler["hooks"][0]["command"]
    subprocess.run(setup + ["--upgrade"], check=True)
    assert hooks.read_bytes() == first and not (other/".codex/config.toml").exists()
    # A prior standalone alias was installed separately. Migrate only the
    # recognized legacy entrypoint, retaining a restorable copy.
    legacy_home = home / "legacy home"
    legacy_cmd = [sys.executable, str(root / "tools/install.py"), "--home", str(legacy_home),
                  "--binary", str(binary)]
    subprocess.run(legacy_cmd, check=True)
    alias = legacy_home / ".agents/skills/amp-swarm/SKILL.md"
    alias.parent.mkdir(parents=True, exist_ok=True)
    legacy = (root / "tests/fixtures/amp-swarm-legacy.md").read_bytes()
    alias.write_bytes(legacy)
    before = set((legacy_home / ".amp-backups").iterdir())
    subprocess.run(legacy_cmd + ["--upgrade"], check=True)
    saved, = set((legacy_home / ".amp-backups").iterdir()) - before
    assert not alias.parent.exists()
    migrated = legacy_home / ".agents/skills/amp"
    assert "amp swarm status" in (migrated / "journal.md").read_text(encoding="utf8")
    assert (saved / "amp-swarm/SKILL.md").read_bytes() == legacy
    assert set(migrated.parent.rglob("SKILL.md")) == {migrated / "SKILL.md"}
    legacy_binary = legacy_home / ".cargo/bin" / exe
    assert "status" in subprocess.check_output([legacy_binary, "help", "swarm"], text=True)
    subprocess.run(legacy_cmd + ["--upgrade"], check=True)
    assert not alias.parent.exists()
    subprocess.run([sys.executable, str(root / "tools/install.py"), "--home", str(legacy_home),
                    "--restore", str(saved)], check=True)
    assert alias.read_bytes() == legacy
    def protected():
        before = set((legacy_home / ".amp-backups").iterdir())
        contents = installer.files(migrated.parent)
        failed = subprocess.run(legacy_cmd + ["--upgrade"], capture_output=True, text=True)
        assert failed.returncode != 0 and "manual" in failed.stderr
        assert set((legacy_home / ".amp-backups").iterdir()) == before
        assert installer.files(migrated.parent) == contents
        assert legacy_binary.read_bytes() == binary.read_bytes()

    alias.write_bytes(legacy + b"\n# Customized\n")
    protected()
    alias.write_text("---\nname: amp-swarm\n---\nPersonal skill\n", encoding="utf8")
    protected()
    alias.write_bytes(legacy)
    extra = alias.parent / "local.md"
    extra.write_text("keep me")
    protected()
    extra.unlink()
    extra.mkdir()
    protected()
    extra.rmdir()
    try:
        extra.symlink_to(alias)
    except OSError:
        pass  # Windows may require elevated privileges to create symbolic links.
    else:
        protected()
        extra.unlink()
    print("Isolated installation, overwrite refusal, upgrade and restore passed.")
