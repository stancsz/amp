"""Offline, matched single-agent workflow fixtures. No live provider is invoked."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REQUEST = {
    "schema_version": 1,
    "operation": "decide",
    "goal": "Choose the fix for empty input. A returns zero. B raises an error.",
    "evidence": ["The existing API promises zero for empty input."],
    "constraints": ["Preserve the public API."],
    "payload": {"options": [{"id": "A", "text": "Return zero"},
                            {"id": "B", "text": "Raise an error"}], "why": True},
}
BROKEN = "def total(values):\n    return sum(values) / len(values) if values else None\n"
FIXED = "def total(values):\n    return sum(values) / len(values) if values else 0\n"
CHECK = "import runpy; f=runpy.run_path('calc.py')['total']; assert f([])==0; assert f([2,4])==3\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", type=Path, default=ROOT / "target/debug/amp")
    parser.add_argument("--skill", type=Path, default=ROOT / "skills/amp/SKILL.md")
    parser.add_argument("--legacy", action="store_true", help="Exercise mandatory legacy task journal")
    args = parser.parse_args()
    binary = args.bin.resolve()
    if os.name == "nt" and not binary.suffix:
        binary = binary.with_suffix(".exe")
    skill = args.skill.read_bytes()
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BABY_ASTRA_", "AMP_", "OPENAI_", "CODEX_"))}
    results = {}
    with tempfile.TemporaryDirectory(prefix="amp-solo-") as temp:
        home = Path(temp)
        env.update(HOME=temp, USERPROFILE=temp, CODEX_HOME=temp)

        def run(command, data=None, success=True):
            counts["commands"] += 1
            proc = subprocess.run(command, cwd=work, env=env, input=data,
                                  text=True, capture_output=True, timeout=20)
            if (proc.returncode == 0) != success:
                raise AssertionError((command, proc.returncode, proc.stdout, proc.stderr))
            return proc

        def snapshot():
            return {str(p.relative_to(work)): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in work.rglob("*") if p.is_file()}

        def append(seq, event):
            packet = json.dumps({"seq": seq, "event": event})
            result = json.loads(run([str(binary), "task", "append", "task.json",
                                     "--request", "-"], packet).stdout)
            assert result["seq"] == seq

        def begin(name):
            nonlocal work, counts
            work = home / name
            work.mkdir()
            counts = {"commands": 0, "synthetic_dispatches": 0, "live_dispatches": 0}
            if args.legacy:
                append(1, {"kind": "start", "objective": name,
                           "outcomes": [{"id": "case", "checks": ["case.passes=yes"]}]})

        def finish(name):
            if args.legacy:
                seq = {"interrupted_fix": 3, "disputed_decision": 4}.get(name, 2)
                append(seq, {"kind": "observe", "fact": "case.passes=yes",
                             "version": 1, "source": "fixture verification"})
            files = snapshot()
            expected = {"intent.once"} if name == "disputed_decision" else {"calc.py", "check.py"}
            if name == "interrupted_fix":
                expected.add("recovery.json")
            if args.legacy:
                expected.add("task.json")
            assert set(files) == expected, files
            if "calc.py" in files:
                assert (work / "calc.py").read_text(encoding="utf-8") == FIXED
                counts["fixed_source_sha256"] = hashlib.sha256(FIXED.encode()).hexdigest()
            results[name] = {**counts, "files_remaining": sorted(files)}

        work = home
        counts = {}
        begin("routine")
        (work / "calc.py").write_text(BROKEN, encoding="utf-8")
        (work / "check.py").write_text(CHECK, encoding="utf-8")
        run([sys.executable, "check.py"], success=False)
        (work / "calc.py").write_text(FIXED, encoding="utf-8")
        run([sys.executable, "check.py"])
        finish("routine_fix")

        begin("interrupted")
        (work / "calc.py").write_text(FIXED, encoding="utf-8")
        (work / "check.py").write_text(CHECK, encoding="utf-8")
        run([sys.executable, "check.py"])
        note = {"goal": "Return zero for empty input", "verified": snapshot(),
                "constraints": ["Preserve the public API"], "next": "Recheck changed inputs"}
        (work / "recovery.json").write_text(json.dumps(note), encoding="utf-8")
        if args.legacy:
            append(2, {"kind": "change", "target": "file"})
        (work / "calc.py").write_text(BROKEN, encoding="utf-8")
        note = json.loads((work / "recovery.json").read_text(encoding="utf-8"))
        assert note["constraints"] == ["Preserve the public API"]
        assert snapshot()["calc.py"] != note["verified"]["calc.py"]
        run([sys.executable, "check.py"], success=False)
        (work / "calc.py").write_text(FIXED, encoding="utf-8")
        run([sys.executable, "check.py"])
        finish("interrupted_fix")

        begin("decision")
        packet = json.dumps(REQUEST)
        base = [str(binary)]
        review = json.loads(run(base + ["validate", "--provider", "fake", "--review",
                                         "--model", "gpt-6.3-astra", "--request", "-"], packet).stdout)
        digest = review["review_sha256"]
        assert len(digest) == 64 and all(c in "0123456789abcdef" for c in digest)
        response = json.loads(run(base + ["run", "--provider", "fake", "--model", "gpt-6.3-astra",
                                           "--once", "intent.once", "--review-sha256", digest,
                                           "--request", "-"] +
                                          (["--journal", "task.json"] if args.legacy else []), packet).stdout)
        receipt = response["receipt"]
        assert receipt["synthetic"] and receipt["dispatch_count"] == 1
        counts["synthetic_dispatches"] += receipt["dispatch_count"]
        finish("disputed_decision")
    print(json.dumps({"skill_sha256": hashlib.sha256(skill).hexdigest(),
                      "scope": "Deterministic fixtures, not agent performance", "cases": results},
                     indent=2))


if __name__ == "__main__":
    main()
