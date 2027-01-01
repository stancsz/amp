"""Exercise installed Markdown commands offline. Host events are fixtures."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import shlex
import sys
import tempfile
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))  # Also support python -I.
from skill_guides import check_commands, check_guides


def examples(home):
    skill = home / ".agents/skills/amp"
    solo = (skill / "SKILL.md").read_text(encoding="utf8")
    swarm = (skill / "delegation.md").read_text(encoding="utf8")
    assert "## Rust CLI" in solo and "amp task show" in solo and "COMPLETE" in solo
    assert "hooks" in solo and "pause" in solo.lower()
    assert "amp swarm assign" in swarm and "amp swarm verify" in swarm
    binary = home / ".cargo/bin" / ("amp.exe" if os.name == "nt" else "amp")
    check_guides(skill, binary)
    for bad in ("`amp task apend JOURNAL`", "'{}' | amp swarm asssign PROJECT_DIR -"):
        try:
            check_commands(binary, {"fixture.md": bad})
        except AssertionError:
            continue
        raise AssertionError(bad)
    with tempfile.TemporaryDirectory() as temp:
        cwd = Path(temp)
        (cwd / "PROJECT_DIR").mkdir()
        def run(command, packet=None):
            args = command.split()
            assert args[0] == "amp" and args[1] in ("task", "swarm")
            return json.loads(subprocess.check_output([binary, *args[1:]], cwd=cwd,
                              input=packet.encode() if packet else None))

        commands = re.findall(r"^echo '(.+)' \| (amp task append .+)$", solo, re.M)
        (start, append), (observe, again) = commands
        assert append == again
        run(append, start)
        show, resume = re.findall(r"^amp task show .+$", solo, re.M)
        # Recovery with an empty PATH uses the trusted installation directly.
        assert shutil.which("amp", path=str(cwd)) is None
        pending = json.loads(subprocess.check_output([binary, *show.split()[1:]],
                             cwd=cwd, env=dict(os.environ, PATH=str(cwd))))
        assert pending == run(resume) and pending["decision"] == "CONTINUE"
        journal = (skill / "journal.md").read_text(encoding="utf8")
        # The journal lists read examples before initialization. Replay them last.
        reads, writes = journal.split("## Coordinate", 1)
        for packet, command in re.findall(r"^'(.+)' \| (amp swarm .+)$", writes, re.M):
            assert run(command, packet)["status"] == "ok"
            if " assign " in command:
                assert run(command, packet)["result"]["duplicate"]
                assigned = run("amp swarm tasks PROJECT_DIR")
                assert assigned["result"]["fix"]["owner"] == "engineer"
        for packet, command in re.findall(r"^(?:'(.+)' \| )?(amp swarm .+)$", reads, re.M):
            assert run(command, packet)["status"] == "ok"
        tasks = run("amp swarm tasks PROJECT_DIR")
        assert tasks["result"]["fix"]["status"] == "verified"
        run(append, observe)
        done = run(show)
        assert done["decision"] == "COMPLETE" and set(done["outcomes"]) == set(tasks["result"])
        run(append, '{"seq":3,"event":{"kind":"change","target":"retry"}}')
        assert run(show)["decision"] == "CONTINUE"
        run(append, observe.replace('"seq":2', '"seq":4').replace('"version":1', '"version":2')
            .replace("passes=yes", "passes=no"))
        assert run(show)["decision"] == "CONTINUE"
        if (home / ".codex/hooks.json").exists():
            stops(home, cwd, pending, done, assigned, tasks)


def stops(home, cwd, pending, done, assigned, tasks):
    base = cwd / "hook-home"
    base.mkdir()
    hooks = json.loads((home / ".codex/hooks.json").read_bytes())["hooks"]
    command, = [handler["command"] for group in hooks["Stop"] for handler in group["hooks"]
                if "range_stop.py" in handler["command"]]
    argv = command if os.name == "nt" else shlex.split(command)
    sid = str(uuid4())
    path = base / "sessions" / ("rollout-" + sid + ".jsonl")
    path.parent.mkdir(exist_ok=True)
    env = dict(os.environ, CODEX_HOME=str(base))
    def check(calls, warning):
        event = dict(hook_event_name="Stop", session_id=sid, turn_id=str(uuid4()),
                     cwd=str(cwd), transcript_path=str(path), stop_hook_active=False)
        with path.open("a", encoding="utf8") as f:
            def write(kind, **payload):
                print(json.dumps(dict(type=kind, payload=payload)), file=f)
            write("turn_context", turn_id=event["turn_id"])
            for n, (name, cmd, result) in enumerate(calls):
                write("response_item", type="function_call", call_id=str(n), name=name, arguments=cmd)
                write("response_item", type="function_call_output", call_id=str(n), output=json.dumps(result))
        def stop():
            return json.loads(subprocess.check_output(argv,
                              env=env, input=json.dumps(event).encode()))
        assert set(stop()) == ({"systemMessage"} if warning else set()), calls
        if warning:
            assert stop() == {}
    edit = ("apply_patch", "", {})
    spawn = ("spawn_agent", "", {})
    complete = ("exec_command", "amp task show JOURNAL", done)
    decision = "python consult.py SCRATCH.md --decision-event event.json"
    required = ("exec_command", decision, dict(checkpoint="split", tier="strong", status="CONSULT_REQUIRED"))
    covered = ("exec_command", decision + " --verify-response response --observation passed",
               dict(checkpoint="split", tier="strong", status="CONSULTED"))
    check([required, edit, complete], True)
    check([required, covered, edit, complete], False)
    check([required, edit, covered, complete], True)
    check([required, (*covered[:2], dict(covered[2], checkpoint="other")), edit, complete], True)
    check([], False)
    check([edit, complete], False)
    check([edit], True)
    check([edit, ("exec_command", "amp --help", done)], True)
    check([("exec_command", "amp task append JOURNAL --request -", pending)], True)
    check([edit, ("exec_command", "amp task show JOURNAL", pending)], True)
    check([complete, edit], True)
    check([spawn, complete], True)
    check([spawn, ("exec_command", "amp swarm tasks DIR", assigned), complete], True)
    check([spawn, ("exec_command", "amp swarm tasks DIR", tasks), complete], False)
    unrelated = dict(tasks, result={"old": tasks["result"]["fix"]})
    check([spawn, ("exec_command", "amp swarm tasks DIR", unrelated), complete], True)
    mixed = dict(tasks, result=dict(tasks["result"], second=assigned["result"]["fix"]))
    parent = dict(done, outcomes=dict(done["outcomes"], second=done["outcomes"]["fix"]))
    check([spawn, ("exec_command", "amp swarm tasks DIR", mixed),
           ("exec_command", "amp task show JOURNAL", parent)], True)
    (cwd / ".codex").mkdir()
    (cwd / ".codex/NO_AUTO_AMP").touch()
    check([edit], False)
