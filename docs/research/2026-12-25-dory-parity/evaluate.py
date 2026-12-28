"""Run paired AMP code tasks or replay their recorded, synthetic outputs."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time

if sys.argv[1:] != ["--judge"]:
    from cases import DEV, HELDOUT

SAFE_CALLS = {"abs", "all", "any", "bool", "dict", "enumerate", "int", "len", "list",
              "max", "min", "range", "reversed", "set", "sorted", "str", "sum", "tuple", "zip",
              "ValueError", "isinstance"}
SAFE_ATTRS = {"append", "add", "count", "index", "get", "lower", "split", "sort", "pop",
              "items", "keys", "values", "strip", "extend", "reverse", "upper", "startswith"}
ARMS = {"dory": ("ollama", "dory2:bf16"), "luna": ("codex", "gpt-6-luna")}


def judge(data):
    """Restricted, subprocess-only execution. No imports, IO or arbitrary attributes."""
    source = data["source"].strip()
    match = re.fullmatch(r"```(?:python|py)?\s*\n(.*?)\n```", source, re.S)
    if match:
        source = match.group(1)
    try:
        tree = ast.parse(source)
        allowed = (ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Assign,
                   ast.AugAssign, ast.AnnAssign, ast.Expr, ast.If, ast.For, ast.While,
                   ast.Break, ast.Continue, ast.Pass, ast.Raise, ast.Name, ast.Load, ast.Store,
                   ast.Constant, ast.List, ast.Tuple, ast.Dict, ast.Set, ast.Subscript, ast.Slice,
                   ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Call,
                   ast.keyword, ast.Attribute, ast.ListComp, ast.SetComp, ast.DictComp,
                   ast.GeneratorExp, ast.comprehension, ast.Lambda, ast.Starred,
                   ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
                   ast.BitOr, ast.BitAnd, ast.LShift, ast.RShift, ast.USub, ast.UAdd, ast.Not,
                   ast.And, ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
                   ast.In, ast.NotIn, ast.Is, ast.IsNot)
        for node in ast.walk(tree):
            if not isinstance(node, allowed):
                raise ValueError("unsupported syntax")
            if isinstance(node, ast.Name) and node.id.startswith("_"):
                raise ValueError("private name")
            if isinstance(node, ast.Attribute) and node.attr not in SAFE_ATTRS:
                raise ValueError("unsupported attribute")
            if isinstance(node, ast.FunctionDef) and (node.decorator_list or node.returns):
                raise ValueError("decorator or annotation")
            if isinstance(node, ast.Call) and not (
                isinstance(node.func, ast.Attribute) or
                isinstance(node.func, ast.Name) and node.func.id in SAFE_CALLS):
                raise ValueError("unsupported call")
        import builtins
        scope = {"__builtins__": {k: getattr(builtins, k) for k in SAFE_CALLS}}
        exec(compile(tree, "<candidate>", "exec"), scope)
        fn = scope[data["name"]]
        results = []
        for args, expected in data["tests"]:
            try:
                actual = fn(*args)
                results.append(type(actual) is type(expected) and actual == expected)
            except Exception:
                results.append(False)
        if data["name"] == "chunk":
            try:
                fn([1], 0)
            except ValueError:
                pass
            else:
                results.append(False)
        return {"passed": all(results), "checks": results}
    except Exception as exc:
        return {"passed": False, "error": type(exc).__name__}


def check(name, source, tests):
    payload = json.dumps({"name": name, "source": source, "tests": tests})
    try:
        proc = subprocess.run([sys.executable, "-I", "-S", "-B", __file__, "--judge"],
                              input=payload, capture_output=True, text=True, timeout=3)
        return json.loads(proc.stdout)
    except (subprocess.TimeoutExpired, ValueError):
        return {"passed": False, "error": "judge_timeout_or_error"}


def packet(case, prior=None):
    name, spec, visible, _ = case
    task = ("Return only Python source code, without Markdown. Implement the requested function. "
            + spec + " Visible examples (arguments, result) " + json.dumps(visible))
    if prior:
        task += (" Previous source " + json.dumps(prior["source"])
                 + " Failed the visible checks. Correct it and return the complete source.")
    return {"schema_version": 1, "operation": "prompt", "goal": "Implement " + name,
            "payload": {"task": task}}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def run(args):
    cases = DEV if args.set == "dev" else HELDOUT
    args.work.mkdir(parents=True, exist_ok=True)
    with args.trace.open("x", encoding="utf-8") as out:
        for index, case in enumerate(cases):
            for arm, (provider, model) in ARMS.items():
                prior = None
                for attempt in range(1, 3):
                    request = packet(case, prior)
                    path = args.work / f"{args.set}-{index}-{arm}-{attempt}.json"
                    path.write_text(json.dumps(request), encoding="utf-8")
                    base = [str(args.amp.resolve()), "--request", str(path.resolve()),
                            "--model", model, "--effort", "high", "--prompt-tokens", "1024",
                            "--timeout-ms", "120000"]
                    review = subprocess.run([base[0], "validate", *base[1:], "--review"],
                                            check=True, capture_output=True, text=True)
                    fingerprint = json.loads(review.stdout)["review_sha256"]
                    marker = args.work / f"{args.set}-{index}-{arm}-{attempt}.once"
                    start = time.perf_counter()
                    proc = subprocess.run([base[0], "run", *base[1:], "--provider", provider,
                                           "--review-sha256", fingerprint, "--once", str(marker.resolve()),
                                           "--no-telemetry"], capture_output=True, text=True)
                    elapsed = round((time.perf_counter() - start) * 1000)
                    try:
                        response = json.loads(proc.stdout)
                    except ValueError:
                        response = {"status": "invalid_output"}
                    source = response.get("contribution", {}).get("text", "")
                    visible = check(case[0], source, case[2]) if source else {"passed": False}
                    row = {"set": args.set, "case": index, "arm": arm, "attempt": attempt,
                           "packet_sha256": digest(request), "status": response.get("status"),
                           "receipt": response.get("receipt"), "exit_code": proc.returncode,
                           "elapsed_ms": elapsed, "source": source, "visible": visible}
                    out.write(json.dumps(row) + "\n")
                    out.flush()
                    print(args.set, index, arm, attempt, row["status"], visible, elapsed, flush=True)
                    if row["status"] != "completed" or visible["passed"]:
                        break
                    prior = row


def replay(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    final = {}
    for row in rows:
        cases = DEV if row["set"] == "dev" else HELDOUT
        case = cases[row["case"]]
        key = row["set"], row["case"], row["arm"]
        prior = final.get(key)
        if row["attempt"] != (prior["attempt"] + 1 if prior else 1):
            raise ValueError("attempt ordering")
        if row["packet_sha256"] != digest(packet(case, prior)):
            raise ValueError("packet mismatch")
        if row["source"] and check(case[0], row["source"], case[2]) != row["visible"]:
            raise ValueError("visible check mismatch")
        receipt = row.get("receipt") or {}
        if receipt.get("dispatch_count") != 1 or receipt.get("synthetic") is not False:
            raise ValueError("invalid receipt")
        if row["status"] == "completed" and receipt.get("served_model") != ARMS[row["arm"]][1]:
            raise ValueError("model mismatch")
        final[key] = row
    for arm in ARMS:
        chosen = [(key, row) for key, row in final.items() if key[2] == arm]
        solved = 0
        for (group, index, _), row in chosen:
            case = (DEV if group == "dev" else HELDOUT)[index]
            solved += bool(row["source"] and check(case[0], row["source"], case[3])["passed"]
                           and row["visible"]["passed"] and row["status"] == "completed")
        calls = [r for r in rows if r["arm"] == arm]
        print(arm, f"{solved}/{len(chosen)} solved", len(calls), "calls",
              sum(r["elapsed_ms"] for r in calls), "ms total",
              statistics.median(r["elapsed_ms"] for r in calls) if calls else 0, "ms median")
    return rows


def main():
    if sys.argv[1:] == ["--judge"]:
        print(json.dumps(judge(json.load(sys.stdin))))
        return
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--amp", type=Path)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--set", choices=("dev", "heldout"), default="dev")
    args = parser.parse_args()
    if args.execute:
        if not args.amp or not args.work:
            parser.error("--execute requires --amp and --work")
        run(args)
    else:
        replay(args.trace)


if __name__ == "__main__":
    main()
