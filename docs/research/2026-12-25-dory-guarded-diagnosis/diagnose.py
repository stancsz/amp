"""Offline diagnosis of the saved guarded pilot. Never executes patches."""
import argparse
import ast
import builtins
import collections
import json
from pathlib import Path
import symtable


def unknown_globals(patch, prefix):
    imports = set()
    for line in prefix.splitlines():
        if line.startswith(("import ", "from ")):
            for node in ast.parse(line).body:
                imports.update(alias.asname or alias.name.split(".")[0] for alias in node.names)
    added = [line[1:].strip() for line in patch.splitlines()
             if line.startswith("+") and not line.startswith("+++")]
    if len(added) != 1:
        raise ValueError("diagnostic expects the saved one-line replacement")
    table = symtable.symtable("def probe(patchings, sentinels):\n    " + added[0], "<patch>", "exec")
    def globals_in(scope):
        names = {s.get_name() for s in scope.get_symbols() if s.is_referenced() and s.is_global()}
        for child in scope.get_children():
            names.update(globals_in(child))
        return names
    return sorted(globals_in(table) - imports - set(dir(builtins)))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("guarded", type=Path)
    p.add_argument("baseline", type=Path)
    a = p.parse_args()
    def rows(case):
        return [json.loads(s) for s in (a.guarded / (case + "-dory") / "trace.jsonl")
                .read_text(encoding="utf8").splitlines()]
    pytest = rows("pytest-dev__pytest-5631")
    sympy = rows("sympy__sympy-13372")
    prefix = next(r["result"]["text"] for r in pytest
                  if r["action"].get("op") == "read" and r["result"].get("start") == 1
                  and "import " in r["result"].get("text", ""))
    patch = (a.guarded / "pytest-dev__pytest-5631-dory/patch.diff").read_text(encoding="utf8")
    luna = (a.baseline / "pytest-dev__pytest-5631-luna/patch.diff").read_text(encoding="utf8")
    # Luna's saved patch is multiline. Use its identity expression as a control.
    assert "any(p.new is s for s in sentinels)" in luna
    control = "+++ b/test.py\n+return len([p for p in patchings if any(p.new is s for s in sentinels)])\n"
    assert unknown_globals(patch, prefix) == ["np"]
    assert not unknown_globals(control, prefix)
    def stats(records):
        actions = [json.dumps(r["action"], sort_keys=True) for r in records]
        return {"calls": len(records), "repeated_actions": len(actions) - len(set(actions)),
                "operations": dict(collections.Counter(r["action"].get("op") for r in records)),
                "tool_errors": sum("error" in r["result"] for r in records),
                "syntax_feedback": sum(r["result"].get("status") == "feedback" for r in records)}
    print(json.dumps({"pytest": stats(pytest), "sympy": stats(sympy),
                      "new_unbound_names": unknown_globals(patch, prefix)}, indent=2))


if __name__ == "__main__":
    main()
