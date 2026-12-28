"""Install, upgrade and restore outside the real home."""
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
exe = "amp.exe" if os.name == "nt" else "amp"
binary = Path(os.environ.get("AMP_BIN") or root / "target/debug" / exe).resolve()
with tempfile.TemporaryDirectory() as temp:
    home = Path(temp).resolve()
    cmd = [sys.executable, str(root / "tools/install.py"), "--home", str(home)]
    fresh = cmd + ["--binary", str(binary)]
    subprocess.run(fresh, check=True)
    skill = home / ".agents/skills/amp"
    installed = home / ".cargo/bin" / exe
    assert installed.read_bytes() == binary.read_bytes()
    assert list((home / ".agents").rglob("SKILL.md")) == [skill / "SKILL.md"]
    assert all((skill/"scripts"/name).is_file() for name in ("auto_amp.py", "install_hook.py", "consult.py"))
    assert (skill / "references/watch.md").read_bytes() == (root / "skills/amp/references/watch.md").read_bytes()
    assert (skill / "SKILL.md").read_text(encoding="utf8").count("## Watch selected threads") == 1
    assert not (home/".codex/hooks.json").exists()
    swarm_guide = skill / "references/swarm.md"
    assert swarm_guide.is_file()
    assert "swarm_runtime.py" not in (skill / "SKILL.md").read_text(encoding="utf8")
    assert "Dispatch through the host" in swarm_guide.read_text(encoding="utf8")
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
        assert memory.is_relative_to(home / ".codex/project-notes")
        assert scratch == memory.parent / "tasks" / task / "SCRATCH.md"
        return memory, scratch

    memory, scratch = notes(home, "first")
    assert memory.name == "MEMORY.md" and "Objective" in scratch.read_text()
    for prompt in ("Mission", "Focus:", "Return to:", "80/20", "10-minute", "20-minute", "Current bet"):
        assert prompt in scratch.read_text(encoding="utf8"), prompt
    assert "Every five distinct completed tasks" in (skill / "SKILL.md").read_text(encoding="utf8")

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
    assert {p.name for p in (home / ".codex").rglob("*") if p.is_file()} == {
        "MEMORY.md", "SCRATCH.md"
    }
    assert subprocess.run(workspace + ["../escape"], env=env, capture_output=True).returncode
    assert subprocess.run(fresh, capture_output=True).returncode != 0
    (skill / "local-marker").write_text("old", encoding="utf8")
    previous = set((home / ".amp-backups").iterdir())
    subprocess.run(fresh + ["--upgrade"], check=True)
    backup, = set((home / ".amp-backups").iterdir()) - previous
    assert not (skill / "local-marker").exists()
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
    alias.parent.mkdir(parents=True)
    legacy = (root / "tests/fixtures/amp-swarm-legacy.md").read_bytes()
    alias.write_bytes(legacy)
    before = set((legacy_home / ".amp-backups").iterdir())
    subprocess.run(legacy_cmd + ["--upgrade"], check=True)
    saved, = set((legacy_home / ".amp-backups").iterdir()) - before
    alias_text = alias.read_text(encoding="utf8")
    assert "swarm_runtime.py" not in alias_text and "amp swarm status" in alias_text
    assert (saved / "amp-swarm-SKILL.md").read_bytes() == legacy
    assert (alias.parent / "../amp/references/swarm.md").is_file()
    legacy_binary = legacy_home / ".cargo/bin" / exe
    assert "status" in subprocess.check_output([legacy_binary, "help", "swarm"], text=True)
    subprocess.run(legacy_cmd + ["--upgrade"], check=True)
    assert alias.read_text(encoding="utf8") == alias_text
    subprocess.run([sys.executable, str(root / "tools/install.py"), "--home", str(legacy_home),
                    "--restore", str(saved)], check=True)
    assert alias.read_bytes() == legacy
    alias.write_text("# Customized\nswarm_runtime.py\n", encoding="utf8")
    failed = subprocess.run(legacy_cmd + ["--upgrade"], capture_output=True, text=True)
    assert failed.returncode != 0 and "manual" in failed.stderr
    assert alias.read_text(encoding="utf8").startswith("# Customized")
    print("Isolated installation, overwrite refusal, upgrade and restore passed.")
