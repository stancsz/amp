"""Replay saved patch hunks through the same syntax guard for both arms."""
import argparse
import json
from pathlib import Path
import tempfile

from guard import check_files, check_sources, FinishGuard


def postimage(patch, case):
    lines = patch.splitlines()
    hunks = [i for i, line in enumerate(lines) if line.startswith("@@ ")]
    expected = "def num_mock_patch_args(function)" if case == "pytest" else "def evalf(x, prec, options)"
    if len(hunks) != 1 or expected not in lines[hunks[0]]:
        raise ValueError("unexpected patch shape")
    body = "\n".join(line[1:] for line in lines[hunks[0] + 1:] if line.startswith((" ", "+")))
    if case == "pytest":
        prefix = "def num_mock_patch_args(function):\n"
    else:
        prefix = "def evalf(x, prec, options):\n    if True:\n        try:\n            if True:\n                pass\n"
    return (prefix + body + "\n").encode()


def controls():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "ok.py").write_text("raise RuntimeError('must not execute')\n", encoding="utf8")
        (root / "bad.py").write_text("x = )\n", encoding="utf8")
        assert not check_files(root, ["ok.py"])
        assert check_files(root, ["bad.py"])
        assert check_files(root, ["../escape.py"])
        assert check_files(root, [".git/private.py"])
        assert check_files(root, ["missing.py"])
        assert check_sources([("large.py", b" " * 1_048_577)])
    state = FinishGuard()
    for expected in ("feedback", "feedback", "blocked"):
        assert state.action()
        assert state.finish([{"error": "syntax"}])["status"] == expected
    assert state.finish([])["status"] == "accept"
    for _ in range(21):
        assert state.action()
    assert not state.action()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    args = parser.parse_args()
    controls()
    results = {}
    for case, ident in (("pytest", "pytest-dev__pytest-5631"), ("sympy", "sympy__sympy-13372")):
        for arm in ("dory", "luna"):
            patch = (args.base / (ident + "-" + arm) / "patch.diff").read_text(encoding="utf8")
            errors = check_sources([(case + ".py", postimage(patch, case))])
            results[case + "/" + arm] = errors
    assert results["pytest/dory"]
    assert not results["pytest/luna"]
    assert not results["sympy/dory"] and not results["sympy/luna"]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
