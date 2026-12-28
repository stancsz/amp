"""Exercise the actual guarded runner with fake dispatch and local Git fixtures."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace

import run_guarded as runner


def exercise(pilot, mode="repair"):
    real_run = subprocess.run
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copyfile(pilot / "prompts.json", root / "prompts.json")
        (root / "grader-dataset.json").write_text("[]", encoding="utf8")
        (root / "startup.log").write_text("synthetic fixture", encoding="utf8")
        (root / "gguf-guard.json").write_text("{}", encoding="utf8")
        containers = {}
        events = []

        def git(folder, *args):
            return real_run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                             "-c", "core.autocrlf=false", "-c", "maintenance.auto=false",
                             "-c", "gc.auto=0", *args], cwd=folder, check=True,
                            capture_output=True, text=True, encoding="utf8").stdout

        def docker(*args, data=None, timeout=120):
            if args[0] == "run":
                name = args[args.index("--name") + 1]
                folder = root / name
                folder.mkdir()
                git(folder, "init", "-q")
                (folder / "sample.py").write_text("x = 1\n", encoding="utf8")
                git(folder, "add", "sample.py")
                git(folder, "commit", "-qm", "fixture")
                containers[name] = folder
                return name
            if args[0] == "cp":
                return ""
            if args[0] == "rm":
                containers.pop(args[-1])
                return ""
            name = args[args.index("/testbed") + 1]
            folder = containers[name]
            command = args[args.index(name) + 1:]
            if command[:2] == ("git", "reset"):
                return ""
            if command[:2] == ("git", "rev-parse"):
                return context_issue["base_commit"]
            if command[0] == "git":
                return git(folder, *command[1:])
            if command[1] == "-c":
                source = command[2].replace('"/testbed"', repr(str(folder)))
                return real_run([sys.executable, "-B", "-c", source], cwd=folder, check=True,
                                capture_output=True, text=True, encoding="utf8").stdout
            action = json.loads(data)
            if action["op"] == "list":
                return '{"entries":["sample.py"]}'
            if action["op"] == "replace":
                path = folder / "sample.py"
                path.write_text(path.read_text(encoding="utf8").replace(action["old"], action["new"]),
                                encoding="utf8")
                return json.dumps({"updated": "sample.py"})
            raise AssertionError(command)

        def fake_run(args, **kwargs):
            if args[1] == "validate":
                return SimpleNamespace(stdout='{"review_sha256":"fixture"}')
            context = json.loads((root / "context.json").read_text(encoding="utf8"))
            step, arm = context["step"], context["arm"]
            actions = [{"op": "replace", "path": "sample.py", "old": "x = 1", "new": "x = )"},
                       {"op": "finish"},
                       {"op": "replace", "path": "sample.py", "old": "x = )", "new": "x = 2"},
                       {"op": "finish"}]
            if mode == "blocked":
                actions = [actions[0]] + [{"op": "finish"}] * 3
            elif mode == "exhausted":
                actions = [{"op": "list", "path": "."}] * 24
            if step == 2 and mode == "repair":
                request = Path(args[args.index("--request") + 1]).read_text(encoding="utf8")
                assert "unmatched" in request and "feedback" in request
            provider, model = runner.repair.ARMS[arm]
            if arm == "dory":
                events.append({**context, "model": runner.gate.DORY, "captured_at": runner.utc()})
                (root / "dory-events.jsonl").write_text(
                    "".join(json.dumps(event) + "\n" for event in events), encoding="utf8")
            response = {"status": "completed", "contribution": {"text": json.dumps(actions[step])},
                        "receipt": {"dispatch_count": 1, "synthetic": False, "provider": provider,
                                    "served_model": model}}
            return SimpleNamespace(stdout=json.dumps(response), returncode=0)

        issues = json.loads((root / "prompts.json").read_text(encoding="utf8"))
        # The runner processes cases sequentially. Resolve the mock reset's
        # requested commit from its actual command instead of using a checkout.
        context_issue = {}
        def tracked_docker(*args, **kwargs):
            if "reset" in args:
                context_issue["base_commit"] = args[-1]
            return docker(*args, **kwargs)

        original_docker, original_subprocess = runner.repair.docker, runner.subprocess
        runner.repair.docker = tracked_docker
        runner.subprocess = SimpleNamespace(run=fake_run, SubprocessError=subprocess.SubprocessError)
        try:
            if mode == "repair":
                runner.run(root, Path("mock-amp"))
            else:
                try:
                    runner.run(root, Path("mock-amp"))
                except ValueError as exc:
                    expected = ("syntax feedback limit exhausted" if mode == "blocked"
                                else "action budget exhausted without accepted finish")
                    assert str(exc) == expected
                else:
                    raise AssertionError("expected runner to stop")
        finally:
            runner.repair.docker, runner.subprocess = original_docker, original_subprocess
        assert not containers and len(issues) == 3
        if mode != "repair":
            traces = list(root.glob("*-dory/trace.jsonl"))
            assert len(traces) == 1
            count = len(traces[0].read_text(encoding="utf8").splitlines())
            assert count == (4 if mode == "blocked" else 24)
            assert not (root / "manifest.json").exists()
            print("Mock runner stopped:", mode, count, "fake calls")
            return
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf8"))
        assert len(manifest["groups"]) == 6
        for group in manifest["groups"]:
            trace = root / group["trace"]["path"]
            rows = [json.loads(line) for line in trace.read_text(encoding="utf8").splitlines()]
            assert len(rows) == 4
            assert rows[1]["result"]["status"] == "feedback"
            assert rows[3]["result"]["status"] == "accept"
            assert rows[2]["action"]["op"] == "replace"
        print("Mock runner: 6 groups, 24 fake calls, feedback then repair in both arms")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("pilot", type=Path)
    pilot = p.parse_args().pilot
    for mode in ("repair", "blocked", "exhausted"):
        exercise(pilot, mode)
