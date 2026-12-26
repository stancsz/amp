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
        for name in ("grader-dataset.json", "images.json", "selection.json"):
            shutil.copyfile(pilot / name, root / name)
        (root / "startup-evidence.log").write_text("synthetic fixture", encoding="utf8")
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
            if mode == "budget":
                assert json.loads(data)["op"] == "list"
                return '{"entries":[]}'
            source = runner.repair.TOOL.read_text(encoding="utf8")
            source = source.replace('ROOT = Path("/testbed").resolve()', "ROOT = Path(" + repr(str(folder)) + ").resolve()")
            result = real_run([sys.executable, "-B", "-c", source], input=data, cwd=folder,
                              capture_output=True, text=True, encoding="utf8", check=True)
            return result.stdout

        def fake_run(args, **kwargs):
            if args[1] == "validate":
                return SimpleNamespace(stdout='{"review_sha256":"fixture"}')
            context = json.loads((root / "context.json").read_text(encoding="utf8"))
            step, arm = context["step"], context["arm"]
            actions = [{"op": "replace", "path": "sample.py", "old": "x = 1", "new": "x = )"},
                       {"op": "read", "path": "sample.py"},
                       {"op": "replace", "path": "sample.py", "old": "x = 1", "new": "x = 2"},
                       {"op": "finish"}]
            if mode == "budget":
                actions = [{"op": "list", "path": "."}] * 24
            if mode == "guided":
                actions.insert(0, {"op": "list", "path": "/"})
            if mode == "failed" and step == 0:
                return SimpleNamespace(stdout=json.dumps({"status": "failed", "code": "provider_failure",
                    "private": "must not be retained", "receipt": {"dispatch_count": 1}}),
                    stderr="must not be retained", returncode=5)
            provider, model = runner.repair.ARMS[arm]
            if arm == "dory":
                events.append({**context, "model": runner.gate.DORY, "captured_at": runner.utc()})
                (root / "dory-events.jsonl").write_text(
                    "".join(json.dumps(event) + "\n" for event in events), encoding="utf8")
            response = {"status": "completed", "contribution": {"text": json.dumps(actions[step])},
                        "receipt": {"dispatch_count": 1, "synthetic": False, "provider": provider,
                                    "served_model": model}}
            if mode == "mismatch":
                response["receipt"]["served_model"] = "unexpected"
                response["contribution"]["text"] = "private response text"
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
            if mode in ("repair", "guided", "budget"):
                runner.run(root, Path("mock-amp"))
            else:
                try:
                    runner.run(root, Path("mock-amp"))
                except ValueError as exc:
                    expected = ("dispatch failure or identity mismatch; no retry" if mode in ("failed", "mismatch")
                                else "action budget exhausted without accepted finish")
                    assert str(exc) == expected
                else:
                    raise AssertionError("expected runner to stop")
        finally:
            runner.repair.docker, runner.subprocess = original_docker, original_subprocess
        assert not containers and len(issues) == 3
        if mode == "mismatch":
            trace = next(root.glob("*-dory/trace.jsonl"))
            raw = trace.read_text(encoding="utf8")
            row = json.loads(raw)
            assert row["result"]["dispatch_category"]["code"] == "served_model_mismatch"
            assert "private response text" not in raw and "unexpected" not in raw
            assert len(list(root.glob("*/trace.jsonl"))) == 1
            print("Mock identity mismatch stopped without retaining response text")
            return
        if mode == "budget":
            groups = json.loads((root / "manifest.json").read_text(encoding="utf8"))["groups"]
            assert len(groups) == 6
            for group in groups:
                rows = (root / group["trace"]["path"]).read_text(encoding="utf8").splitlines()
                assert len(rows) == 24 and group["outcome"] == "action_budget_exhausted"
            print("Mock budget: six independent groups, 144 fake calls total")
            return
        if mode == "failed":
            trace = next(root.glob("*-dory/trace.jsonl"))
            raw = trace.read_text(encoding="utf8")
            row = json.loads(raw)
            assert row["result"]["dispatch_category"] == {
                "status": "failed", "code": "provider_failure", "exit_code": 5}
            assert "must not be retained" not in raw
            assert len(list(root.glob("*/trace.jsonl"))) == 1
            print("Mock failure stopped with sanitized category")
            return
        if mode == "guided":
            assert not containers
            for group in json.loads((root / "manifest.json").read_text(encoding="utf8"))["groups"]:
                directory = (root / group["trace"]["path"]).parent
                rows = [json.loads(line) for line in (directory / "trace.jsonl").read_text(encoding="utf8").splitlines()]
                assert len(rows) == 5
                assert rows[0]["result"]["error"] == "invalid repository path"
                assert rows[0]["result"]["detail"] == "Use a repository-relative path such as src/module.py."
                assert rows[1]["result"]["error"] == "invalid Python syntax"
                assert rows[2]["result"]["text"] == "x = 1"
                assert rows[4]["result"]["status"] == "accept"
                for request in directory.glob("request-*.json"):
                    assert runner.GUIDANCE in json.loads(request.read_text(encoding="utf8"))["payload"]["task"]
            print("Mock shared guidance verified for six groups")
            return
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
            assert rows[0]["result"]["error"] == "invalid Python syntax"
            assert rows[1]["result"]["text"] == "x = 1"
            assert rows[3]["result"]["status"] == "accept"
            assert rows[2]["action"]["op"] == "replace"
        print("Mock runner: 6 groups, 24 fake calls, atomic rejection then valid repair in both arms")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("pilot", type=Path)
    pilot = p.parse_args().pilot
    for mode in ("repair", "guided", "failed", "mismatch", "budget"):
        exercise(pilot, mode)
