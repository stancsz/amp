"""Conditional, verifier-gated retries for the frozen V2 task set."""

from __future__ import annotations

import argparse
from collections import Counter
from collections import defaultdict
import hashlib
import json
import random
import sys
from pathlib import Path

import benchmark as base

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
INPUT = RUNS / "paired.jsonl"
OUTPUT = RUNS / "recovery-3-retries.jsonl"
SUMMARY = RUNS / "recovery-3-summary.json"
LOCAL_ARM = "gemma_3_retries"
ASTRA_ARM = "astra_hint_gemma_3_retries"
GENERIC_FAIL = "The hidden verifier rejected the previous attempt. Re-check the original task constraints and try again. The expected answer is not provided."


def latest_rows(path: Path) -> dict[str, dict]:
    latest = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            latest[row["task_id"]] = row
    return latest


def baseline() -> tuple[dict[str, dict], dict[str, dict]]:
    tasks = {task["task_id"]: task for task in base.read_tasks()}
    rows = latest_rows(INPUT)
    expected = set(tasks) - base.EVALUATION_EXCLUDED
    if set(rows) != expected:
        raise SystemExit(f"V2 baseline coverage mismatch: expected {len(expected)}, observed {len(rows)}")
    expected_hash = hashlib.sha256(base.TASKS.read_bytes()).hexdigest()
    summary = json.loads((RUNS / "summary.json").read_text(encoding="utf-8"))
    if summary.get("suite_sha256") != expected_hash or summary.get("rows") != 80:
        raise SystemExit("V2 baseline summary does not match the frozen task file")
    return tasks, rows


def passed(task: dict, call: dict | None) -> bool:
    return bool(call and base.call_ok(call, base.MODEL, True) and base.grade(task, base.call_text(call)))


def should_retry(first_pass: bool, attempts: list[dict]) -> bool:
    return not first_pass and len(attempts) < 3 and not (attempts and attempts[-1].get("passed"))


def retry_packet(task: dict, previous: str, trial: int) -> dict:
    goal = (f"This is verifier-gated recovery trial {trial} of 3.\nTASK:\n{task['prompt']}\n"
            f"PREVIOUS ANSWER:\n{previous}\nVERIFIER:\n{GENERIC_FAIL}\n"
            "Return only a corrected JSON object. Do not claim success; the external verifier will check it.")
    return {"schema_version": 1, "operation": "ask", "goal": goal, "payload": {}}


def hint_packet(task: dict, previous: str, trial: int) -> dict:
    goal = (f"Provide one diagnostic hint for verifier-gated recovery trial {trial} of 3.\n"
            f"TASK:\n{task['prompt']}\nPREVIOUS 4B ANSWER:\n{previous}\nVERIFIER:\n{GENERIC_FAIL}\n"
            "Name one rule or check the model should revisit. Never provide the final value, selected ID, answer JSON, solution code, or worked calculation.")
    return {"schema_version": 1, "operation": "ask", "goal": goal, "payload": {}}


def aided_packet(task: dict, previous: str, hint: str, trial: int) -> dict:
    goal = (f"This is verifier-gated recovery trial {trial} of 3.\nTASK:\n{task['prompt']}\n"
            f"PREVIOUS ANSWER:\n{previous}\nVERIFIER:\n{GENERIC_FAIL}\nASTRA HINT:\n{hint}\n"
            "Check the hint against the task and return only a corrected JSON object. The hidden expected answer is not provided.")
    return {"schema_version": 1, "operation": "ask", "goal": goal, "payload": {}}


def run(amp_exe: str, only_task: str | None = None) -> None:
    tasks, original = baseline()
    base.AMP_EXE = amp_exe
    suite_hash = hashlib.sha256(base.TASKS.read_bytes()).hexdigest()
    existing = latest_rows(OUTPUT) if OUTPUT.exists() else {}
    RUNS.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8", newline="\n") as stream:
        task_ids = [only_task] if only_task else sorted(original)
        if any(task_id not in original for task_id in task_ids):
            raise SystemExit(f"unknown scored task: {only_task}")
        for task_id in task_ids:
            task = tasks[task_id]
            initial = original[task_id].get("direct", {})
            first_pass = passed(task, initial)
            record = existing.get(task_id, {
                "task_id": task_id,
                "group": task["group"],
                "category": task["category"],
                "suite_sha256": suite_hash,
                "baseline_pass": first_pass,
                "baseline_status": initial.get("result", {}).get("status", "missing"),
                "baseline_receipt_id": initial.get("result", {}).get("receipt_id"),
                LOCAL_ARM: [],
                ASTRA_ARM: [],
            })

            def checkpoint() -> None:
                stream.write(base.canonical(record) + "\n")
                stream.flush()
                existing[task_id] = dict(record)

            if first_pass:
                if not record.get("skipped_after_baseline_pass"):
                    record["skipped_after_baseline_pass"] = True
                    checkpoint()
                continue

            previous = base.call_text(initial)
            local_trials = record.setdefault(LOCAL_ARM, [])
            while should_retry(first_pass, local_trials):
                trial = len(local_trials) + 1
                call = base.invoke(retry_packet(task, previous, trial), "ollama", base.MODEL, task_id,
                                   f"local-retry-{trial}")
                trial_pass = passed(task, call)
                local_trials.append({"trial": trial, "call": call, "passed": trial_pass,
                                     "verifier_feedback": "PASS" if trial_pass else "FAIL"})
                checkpoint()
                if trial_pass:
                    break
                previous = base.call_text(call)

            rounds = record.setdefault(ASTRA_ARM, [])
            while True:
                if rounds and rounds[-1].get("passed"):
                    break
                if rounds and "passed" not in rounds[-1] and "answer_call" not in rounds[-1]:
                    current = rounds[-1]
                    trial = current["trial"]
                else:
                    if not should_retry(first_pass, rounds):
                        break
                    trial = len(rounds) + 1
                    current = {"trial": trial}
                    rounds.append(current)
                    checkpoint()
                previous = base.call_text(initial)
                for prior in reversed(rounds[:trial - 1]):
                    if prior.get("answer_call"):
                        previous = base.call_text(prior["answer_call"])
                        break
                if "hint_call" not in current:
                    current["hint_call"] = base.invoke(hint_packet(task, previous, trial), "codex", "gpt-6.3-astra",
                                                        task_id, f"astra-hint-retry-{trial}",
                                                        once_namespace="2026-12-20-4b-dose-response")
                    current["hint_leaked"] = base.hint_leaks(task, base.call_text(current["hint_call"]))
                    checkpoint()
                hint_call = current["hint_call"]
                hint_ok = base.call_ok(hint_call, "gpt-6.3-astra") and not current.get("hint_leaked", False)
                if not hint_ok:
                    current["passed"] = False
                    current["verifier_feedback"] = "FAIL"
                    checkpoint()
                    continue
                if "answer_call" not in current:
                    current["answer_call"] = base.invoke(aided_packet(task, previous, base.call_text(hint_call), trial),
                                                         "ollama", base.MODEL, task_id, f"gemma-hint-retry-{trial}")
                    checkpoint()
                trial_pass = passed(task, current["answer_call"])
                current["passed"] = trial_pass
                current["verifier_feedback"] = "PASS" if trial_pass else "FAIL"
                checkpoint()
                if trial_pass:
                    break
                previous = base.call_text(current["answer_call"])
            print(task_id, "baseline-failed", "local", len(local_trials), "astra", len(rounds), flush=True)


def stat_pairs(pairs: list[tuple[bool, bool]]) -> dict:
    return base.paired_stats(pairs, seed=base.SEED + 3)


def score() -> dict:
    tasks, original = baseline()
    rows = latest_rows(OUTPUT)
    expected = set(original)
    if set(rows) != expected:
        raise SystemExit(f"retry coverage mismatch: expected {len(expected)}, observed {len(rows)}")
    suite_hash = hashlib.sha256(base.TASKS.read_bytes()).hexdigest()
    if any(row.get("suite_sha256") != suite_hash for row in rows.values()):
        raise SystemExit("retry records do not match the frozen task hash")

    baseline_pass: dict[str, bool] = {}
    local_final: dict[str, bool] = {}
    local_any: dict[str, bool] = {}
    aided_final: dict[str, bool] = {}
    aided_any: dict[str, bool] = {}
    local_rounds = [0, 0, 0]
    aided_rounds = [0, 0, 0]
    local_active = [0, 0, 0]
    aided_active = [0, 0, 0]
    leak_count = 0
    integrity = Counter()
    status_counts = Counter()
    usage = Counter()
    seconds = Counter()
    cats: dict[str, dict[str, list[bool]]] = {}
    groups: dict[str, dict[str, list[bool]]] = defaultdict(lambda: {"baseline": [], "local_final": [], "astra_final": []})

    for task_id in original:
        task = tasks[task_id]
        record = rows[task_id]
        initial = original[task_id].get("direct", {})
        bp = passed(task, initial)
        baseline_pass[task_id] = bp
        local_trials = record.get(LOCAL_ARM, [])
        rounds = record.get(ASTRA_ARM, [])
        if bp and (local_trials or rounds):
            raise SystemExit(f"baseline pass unexpectedly retried: {task_id}")
        if not bp and (len(local_trials) > 3 or len(rounds) > 3):
            raise SystemExit(f"retry limit exceeded: {task_id}")
        previous_pass = bp
        for index in range(3):
            if index < len(local_trials):
                attempt = local_trials[index]
                call = attempt.get("call", {})
                status_counts["local:" + call.get("result", {}).get("status", "missing")] += 1
                ok = base.call_ok(call, base.MODEL, True)
                integrity["local_calls"] += 1
                integrity["accepted_local_receipts"] += ok
                usage["local_tokens"] += ((call.get("result", {}).get("receipt", {}).get("input_tokens") or 0)
                                           + (call.get("result", {}).get("receipt", {}).get("output_tokens") or 0))
                seconds["local_seconds"] += (call.get("result", {}).get("receipt", {}).get("elapsed_ms") or 0) / 1000
                passed_now = bool(ok and base.grade(task, base.call_text(call)))
                if passed_now != bool(attempt.get("passed")):
                    raise SystemExit(f"saved local verifier decision disagrees: {task_id} trial {index + 1}")
                local_active[index] += 1
                if passed_now and not previous_pass:
                    local_rounds[index] += 1
                previous_pass = previous_pass or passed_now
        local_final[task_id] = previous_pass
        local_any[task_id] = previous_pass

        previous_pass = bp
        had_leak = False
        for index in range(3):
            if index < len(rounds):
                attempt = rounds[index]
                hint = attempt.get("hint_call", {})
                status_counts["astra:" + hint.get("result", {}).get("status", "missing")] += 1
                leak = base.hint_leaks(task, base.call_text(hint))
                had_leak = had_leak or leak
                leak_count += leak
                hint_ok = base.call_ok(hint, "gpt-6.3-astra") and not leak
                integrity["astra_hint_calls"] += 1
                integrity["accepted_astra_receipts"] += base.call_ok(hint, "gpt-6.3-astra")
                integrity["hint_leaks"] += leak
                usage["astra_tokens"] += ((hint.get("result", {}).get("receipt", {}).get("input_tokens") or 0)
                                           + (hint.get("result", {}).get("receipt", {}).get("output_tokens") or 0))
                seconds["astra_seconds"] += (hint.get("result", {}).get("receipt", {}).get("elapsed_ms") or 0) / 1000
                answer = attempt.get("answer_call")
                if answer:
                    status_counts["aided_local:" + answer.get("result", {}).get("status", "missing")] += 1
                    answer_ok = base.call_ok(answer, base.MODEL, True)
                    integrity["aided_local_calls"] += 1
                    integrity["accepted_aided_local_receipts"] += answer_ok
                    usage["aided_local_tokens"] += ((answer.get("result", {}).get("receipt", {}).get("input_tokens") or 0)
                                                     + (answer.get("result", {}).get("receipt", {}).get("output_tokens") or 0))
                    seconds["aided_local_seconds"] += (answer.get("result", {}).get("receipt", {}).get("elapsed_ms") or 0) / 1000
                    passed_now = bool(hint_ok and not had_leak and answer_ok and base.grade(task, base.call_text(answer)))
                else:
                    passed_now = False
                if passed_now != bool(attempt.get("passed")):
                    raise SystemExit(f"saved Astra verifier decision disagrees: {task_id} trial {index + 1}")
                aided_active[index] += 1
                if passed_now and not previous_pass:
                    aided_rounds[index] += 1
                previous_pass = previous_pass or passed_now
        aided_final[task_id] = previous_pass
        aided_any[task_id] = previous_pass

        category = task["category"]
        category_data = cats.setdefault(category, {"baseline": [], "local_final": [], "astra_final": []})
        category_data["baseline"].append(bp)
        category_data["local_final"].append(local_final[task_id])
        category_data["astra_final"].append(aided_final[task_id])
        group_data = groups[task["group"]]
        group_data["baseline"].append(bp)
        group_data["local_final"].append(local_final[task_id])
        group_data["astra_final"].append(aided_final[task_id])

    total = len(original)
    first_count = sum(baseline_pass.values())
    local_count = sum(local_final.values())
    aided_count = sum(aided_final.values())
    failures = total - first_count
    execution_slices: dict[str, Counter] = defaultdict(Counter)
    for task_id in original:
        if baseline_pass[task_id]:
            continue
        rounds = rows[task_id].get(ASTRA_ARM, [])
        anomaly = any(not base.call_ok(attempt.get("hint_call", {}), "gpt-6.3-astra")
                      or (attempt.get("answer_call") is not None
                          and not base.call_ok(attempt["answer_call"], base.MODEL, True))
                      for attempt in rounds)
        slice_name = "assisted_execution_anomaly" if anomaly else "all_assisted_calls_completed"
        local_ok, aided_ok = local_final[task_id], aided_final[task_id]
        outcome = ("both_recovered" if local_ok and aided_ok else
                   "assisted_only" if aided_ok else
                   "local_only" if local_ok else "neither_recovered")
        execution_slices[slice_name]["cases"] += 1
        execution_slices[slice_name][outcome] += 1
    result = {
        "suite_sha256": suite_hash,
        "tasks": total,
        "first_pass": {"pass": first_count, "n": total, "rate": first_count / total, "failures_eligible_for_retry": failures},
        "local_three_retry": {"final_pass": local_count, "n": total, "rate": local_count / total,
                              "recovered": local_count - first_count, "recovery_rate_among_failures": (local_count - first_count) / failures if failures else 0,
                              "accepted_on_retry": local_rounds, "attempted_by_trial": local_active,
                              "any_trial_passed": sum(local_any.values())},
        "astra_hint_three_retry": {"final_pass": aided_count, "n": total, "rate": aided_count / total,
                                   "recovered": aided_count - first_count, "recovery_rate_among_failures": (aided_count - first_count) / failures if failures else 0,
                                   "accepted_on_retry": aided_rounds, "attempted_by_trial": aided_active,
                                   "any_trial_passed": sum(aided_any.values()), "hint_leaks": leak_count},
        "by_category": {category: {name: {"pass": sum(values), "n": len(values), "rate": sum(values) / len(values)}
                                   for name, values in groups.items()} for category, groups in cats.items()},
        "by_group": {group: {name: {"pass": sum(values), "n": len(values), "rate": sum(values) / len(values)}
                             for name, values in values_by_arm.items()} for group, values_by_arm in groups.items()},
        "failed_case_recovery_by_assisted_execution_status": {name: dict(counts)
                                                              for name, counts in execution_slices.items()},
        "paired": {"local_final_vs_first_pass": stat_pairs([(baseline_pass[k], local_final[k]) for k in original]),
                   "astra_final_vs_first_pass": stat_pairs([(baseline_pass[k], aided_final[k]) for k in original]),
                   "astra_final_vs_local_final": stat_pairs([(local_final[k], aided_final[k]) for k in original])},
        "paired_by_group": {group: {
            "local_vs_first_pass": stat_pairs(list(zip(values["baseline"], values["local_final"]))),
            "astra_vs_first_pass": stat_pairs(list(zip(values["baseline"], values["astra_final"]))),
            "astra_vs_local": stat_pairs(list(zip(values["local_final"], values["astra_final"]))),
        } for group, values in groups.items()},
        "usage": {**usage, **seconds,
                  "astra_tokens_per_recovered_case": usage["astra_tokens"] / (aided_count - first_count) if aided_count > first_count else None,
                  "astra_seconds_per_recovered_case": seconds["astra_seconds"] / (aided_count - first_count) if aided_count > first_count else None,
                  "local_tokens_per_recovered_case": usage["local_tokens"] / (local_count - first_count) if local_count > first_count else None,
                  "combined_aided_tokens_per_recovered_case": (usage["astra_tokens"] + usage["aided_local_tokens"]) / (aided_count - first_count) if aided_count > first_count else None},
        "integrity": {**integrity, "retry_attempts": sum(local_active) + sum(aided_active),
                      "status_counts": dict(status_counts)},
    }
    SUMMARY.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("check", "run", "score"))
    parser.add_argument("--amp-path", default="amp")
    parser.add_argument("--task")
    args = parser.parse_args()
    if args.command == "check":
        tasks, rows = baseline()
        failures = sum(not passed(tasks[task_id], row.get("direct", {})) for task_id, row in rows.items())
        assert len(rows) == 80 and failures == 45, (len(rows), failures)
        assert not should_retry(True, [])
        assert should_retry(False, [])
        assert should_retry(False, [{"passed": False}])
        assert not should_retry(False, [{"passed": True}])
        assert not should_retry(False, [{"passed": False}] * 3)
        assert base.hint_leaks(tasks["control/basic-15"], "If none qualify, use the specified fallback.") is False
        print(f"PASS frozen tasks={len(tasks)} first_pass_failures={failures}")
    elif args.command == "run":
        run(args.amp_path, args.task)
    else:
        score()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
