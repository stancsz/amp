"""Offline syntax replay of saved patch hunks. Never executes patched code."""
import argparse
import json
from pathlib import Path


def postimage(patch):
    # This pilot's pytest patch has one function-local hunk. This synthetic
    # wrapper checks its syntax only, not the complete repository file.
    lines = patch.splitlines()
    hunks = [i for i, line in enumerate(lines) if line.startswith("@@ ")]
    if len(hunks) != 1 or "def num_mock_patch_args(function)" not in lines[hunks[0]]:
        raise ValueError("unexpected patch shape")
    body = [line[1:] for line in lines[hunks[0] + 1:] if line.startswith((" ", "+"))]
    return "def num_mock_patch_args(function):\n" + "\n".join(body) + "\n"


def check(source):
    try:
        compile(source, "<modified-python>", "exec")
        return {"valid": True}
    except SyntaxError as exc:
        return {"valid": False, "error": exc.msg, "line": exc.lineno}


def equality_counterexample():
    class Ambiguous:
        def __eq__(self, other):
            return self

        def __bool__(self):
            raise ValueError("ambiguous truth value")

    value, sentinel = Ambiguous(), object()
    try:
        value in [sentinel]
    except ValueError:
        pass
    else:
        raise AssertionError("expected ambiguous equality")
    assert not any(value is s for s in [sentinel])
    assert any(sentinel is s for s in [sentinel])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    args = parser.parse_args()
    case = "pytest-dev__pytest-5631"
    results = {}
    for arm in ("dory", "luna"):
        patch = (args.base / (case + "-" + arm) / "patch.diff").read_text(encoding="utf8")
        results[arm] = check(postimage(patch))
    assert results["dory"]["valid"] is False
    assert results["luna"]["valid"] is True
    # Balanced and unbalanced expressions provide unrelated controls.
    assert check("def f():\n    return len([1])\n")["valid"]
    assert not check("def f():\n    return len([1]))\n")["valid"]
    equality_counterexample()
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
