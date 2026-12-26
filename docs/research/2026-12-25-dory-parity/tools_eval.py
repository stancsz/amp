"""Matched AMP tool-use scaffold for synthetic issue repositories."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import time

from evaluate import ARMS, check, digest
from repo_cases import DEV, HELDOUT

LIMIT = 6


def initial(case):
    return {"spec.txt": case[1], "solution.py": case[2]}


def packet(case, history, version=3):
    if version == 3:
        task = ("Repair solution.py to satisfy the specification. The current source and "
                "specification are provided below. Return exactly one JSON action object. "
                "Use {\"action\":\"write\",\"source\":\"complete Python source\"} to replace "
                "solution.py, {\"action\":\"test\"} to run visible tests, and "
                "{\"action\":\"finish\"} when done. No imports are allowed. "
                "Specification: " + case[1] + " Initial source: " + case[2] +
                " Tool history: " + json.dumps(history))
        return {"schema_version": 1, "operation": "prompt", "goal": "Repair the repository",
                "payload": {"task": task}}
    task = ("Repair the issue in the repository using the tools. Return exactly one JSON "
            "action object. Available actions are {\"action\":\"read\",\"file\":\"spec.txt\"} "
            "or solution.py, {\"action\":\"write\",\"source\":\"complete Python source\"} "
            "to replace solution.py, {\"action\":\"test\"} to run visible tests, and "
            "{\"action\":\"finish\"} to finish. No imports are allowed. "
            "Issue: repair " + case[0] + ". " +
            (("Specification: " + case[1] + " ") if version == 2 else "") +
            "Files: spec.txt, solution.py. "
            "Tool history: " + json.dumps(history))
    return {"schema_version": 1, "operation": "prompt", "goal": "Repair the repository",
            "payload": {"task": task}}


def action_result(case, files, source):
    try:
        match = re.fullmatch(r"```(?:json)?\s*\n(.*?)\n```", source.strip(), re.S)
        action = json.loads(match.group(1) if match else source)
        kind = action["action"]
        if kind == "read" and set(action) == {"action", "file"} and action["file"] in files:
            return {"content": files[action["file"]]}, False
        if kind == "write" and set(action) == {"action", "source"}:
            candidate = action["source"]
            if not isinstance(candidate, str) or len(candidate) > 8192:
                raise ValueError("source size")
            files["solution.py"] = candidate
            return {"written": "solution.py"}, False
        if kind == "test" and set(action) == {"action"}:
            return check(case[0], files["solution.py"], case[3]), False
        if kind == "finish" and set(action) == {"action"}:
            return {"finished": True}, True
    except (ValueError, KeyError, TypeError):
        pass
    return {"error": "invalid action"}, False


def run(args):
    cases = DEV if args.set == "dev" else HELDOUT
    args.work.mkdir(parents=True, exist_ok=True)
    with args.trace.open("x", encoding="utf-8") as out:
        for i in range(args.start, args.stop if args.stop is not None else len(cases)):
            case = cases[i]
            for arm, (provider, model) in ARMS.items():
                files = initial(case)
                history = []
                directory = args.work / f"{args.set}-{i}-{arm}"
                directory.mkdir(exist_ok=False)
                for name, contents in files.items():
                    (directory / name).write_text(contents, encoding="utf-8")
                for step in range(LIMIT):
                    request = packet(case, history)
                    request_path = directory / f"request-{step}.json"
                    request_path.write_text(json.dumps(request), encoding="utf-8")
                    base = [str(args.amp.resolve()), "--request", str(request_path.resolve()),
                            "--model", model, "--effort", "high", "--prompt-tokens", "2304",
                            "--timeout-ms", "120000"]
                    review = subprocess.run([base[0], "validate", *base[1:], "--review"],
                                            check=True, capture_output=True, text=True)
                    fingerprint = json.loads(review.stdout)["review_sha256"]
                    start = time.perf_counter()
                    result = subprocess.run([base[0], "run", *base[1:], "--provider", provider,
                        "--review-sha256", fingerprint, "--once", str((directory / f"{step}.once").resolve()),
                        "--no-telemetry"], capture_output=True, text=True)
                    elapsed = round((time.perf_counter() - start) * 1000)
                    try:
                        response = json.loads(result.stdout)
                    except ValueError:
                        response = {"status": "invalid_output"}
                    source = response.get("contribution", {}).get("text", "")
                    tool, finished = action_result(case, files, source) if source else ({"error": "no contribution"}, False)
                    (directory / "solution.py").write_text(files["solution.py"], encoding="utf-8")
                    row = {"set": args.set, "case": i, "arm": arm, "step": step,
                           "packet_version": 3, "packet_sha256": digest(request), "source": source, "tool": tool,
                           "finished": finished, "status": response.get("status"),
                           "receipt": response.get("receipt"), "exit_code": result.returncode,
                           "elapsed_ms": elapsed}
                    out.write(json.dumps(row) + "\n")
                    out.flush()
                    print(args.set, i, arm, step, row["status"], tool.get("error", ""), elapsed, flush=True)
                    history.append({"action": source, "result": tool})
                    if finished or row["status"] != "completed":
                        break


def replay(path):
    states = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        cases = DEV if row["set"] == "dev" else HELDOUT
        case = cases[row["case"]]
        key = row["set"], row["case"], row["arm"]
        if key not in states:
            states[key] = (initial(case), [], False, 0)
        files, history, ended, elapsed = states[key]
        if ended or row["step"] != len(history) or row["step"] >= LIMIT:
            raise ValueError("invalid step ordering")
        versions = [row["packet_version"]] if "packet_version" in row else [1, 2]
        if not any(row["packet_sha256"] == digest(packet(case, history, v)) for v in versions):
            raise ValueError("packet mismatch")
        receipt = row.get("receipt") or {}
        if receipt.get("dispatch_count") != 1 or receipt.get("synthetic") is not False:
            raise ValueError("invalid receipt")
        if row["status"] == "completed" and receipt.get("served_model") != ARMS[row["arm"]][1]:
            raise ValueError("model mismatch")
        tool, finished = action_result(case, files, row["source"]) if row["source"] else ({"error": "no contribution"}, False)
        if tool != row["tool"] or finished != row["finished"]:
            raise ValueError("tool replay mismatch")
        history.append({"action": row["source"], "result": tool})
        states[key] = files, history, finished or row["status"] != "completed", elapsed + row["elapsed_ms"]
    scores = {}
    for arm in ARMS:
        entries = [(key, value) for key, value in states.items() if key[2] == arm]
        solved = 0
        for (group, i, _), (files, history, ended, _) in entries:
            case = (DEV if group == "dev" else HELDOUT)[i]
            finished = bool(history and history[-1]["result"].get("finished"))
            success = bool(ended and finished and check(case[0], files["solution.py"], case[3])["passed"]
                           and check(case[0], files["solution.py"], case[4])["passed"])
            scores[group, i, arm] = success
            solved += success
        print(arm, f"{solved}/{len(entries)} solved", sum(len(v[1]) for _, v in entries),
              "calls", sum(v[3] for _, v in entries), "ms total")
    return scores


def main():
    p = argparse.ArgumentParser()
    p.add_argument("trace", type=Path)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--amp", type=Path)
    p.add_argument("--work", type=Path)
    p.add_argument("--set", choices=("dev", "heldout"), default="dev")
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--stop", type=int)
    a = p.parse_args()
    if a.execute:
        if not a.amp or not a.work:
            p.error("--execute requires --amp and --work")
        cases = DEV if a.set == "dev" else HELDOUT
        if not 0 <= a.start < (a.stop or len(cases)) <= len(cases):
            p.error("invalid range")
        run(a)
    else:
        replay(a.trace)


if __name__ == "__main__":
    main()
