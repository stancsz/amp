"""Offline validation of boundary-study records. No provider dispatch or scoring."""
import argparse
import hashlib
import json
from pathlib import Path

ARMS = ("solo", "amp")
COHORTS = ("hard", "retry")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def blob(root, ref):
    require(isinstance(ref, dict) and set(ref) == {"path", "sha256"}, "invalid blob reference")
    path = (root / ref["path"]).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(), "missing or unsafe blob")
    data = path.read_bytes()
    require(digest(data) == ref["sha256"], "blob hash mismatch")
    return data


def attempts(root, rows, limit, oracle, binding=None):
    require(isinstance(rows, list) and 1 <= len(rows) <= limit, "attempt cap")
    seen = set()
    verdicts = []
    for n, row in enumerate(rows, 1):
        require(row["number"] == n and row["id"] not in seen, "attempt identity")
        seen.add(row["id"])
        require(not verdicts or verdicts[-1] != "pass", "attempt after acceptance")
        receipt = json.loads(blob(root, row["receipt"]))
        require(receipt["attempt_id"] == row["id"] and receipt["oracle"] == oracle,
                "receipt binding")
        if binding is not None:
            require(receipt.get("binding") == binding, "evaluation receipt binding")
        status = receipt["verdict"]
        require(status in ("pass", "fail", "timeout", "incomplete", "blocked"), "invalid verdict")
        if status in ("pass", "fail"):
            blob(root, row["artifact"])
            require(receipt["artifact_sha256"] == row["artifact"]["sha256"], "artifact binding")
        require(status != "blocked", "blocked evidence requires quarantine")
        verdicts.append(status)
    require(verdicts[-1] == "pass" or len(rows) == limit, "unfinished attempts")
    return verdicts


def classify(root, task, policy):
    require(len(task["screen"]) == policy["screen_repeats"], "screen repeat count")
    classes = []
    for index, run in enumerate(task["screen"]):
        require(run["provider"] == "luna", "screen must be solo Luna")
        v = attempts(root, run["attempts"], policy["attempts"], task["oracle"],
                     {"task": task["id"], "snapshot": task["snapshot"]["sha256"],
                      "role": "screen", "repeat": index})
        classes.append("first" if v[0] == "pass" else "retry" if "pass" in v else "hard")
    return classes[0] if len(set(classes)) == 1 else "unstable"


def validate(root, doc, mode):
    policy = doc["policy"]
    require(policy["attempts"] == 3 and policy["screen_repeats"] == 2, "unexpected policy")
    tasks = {}
    snapshots = set()
    attempt_ids = set()
    counts = {k: 0 for k in ("first", "retry", "hard", "unstable")}
    for task in doc["screened"]:
        key = task["id"]
        require(key not in tasks, "duplicate task")
        require(task["split"] in ("dev", "pilot", "confirm"), "invalid split")
        blob(root, task["snapshot"])
        require(task["snapshot"]["sha256"] not in snapshots, "duplicate snapshot")
        snapshots.add(task["snapshot"]["sha256"])
        for expected in ("pass", "fail"):
            control = task["controls"][expected]
            require(attempts(root, [control], 1, task["oracle"],
                             {"task": key, "snapshot": task["snapshot"]["sha256"],
                              "role": "control", "expected": expected}) == [expected], "invalid oracle control")
        group = classify(root, task, policy)
        counts[group] += 1
        tasks[key] = (task, group)
    selected = {}
    for item in doc["selected"]:
        key = item["id"]
        require(key in tasks and key not in selected, "unknown or duplicate selection")
        task, group = tasks[key]
        require(group in COHORTS and group == item["cohort"], "ineligible cohort")
        require(task["split"] in ("pilot", "confirm"), "development leakage")
        selected[key] = group
    require(selected, "empty selection")
    require(mode in ("fixture", "pilot", "confirm"), "invalid mode")
    if mode != "fixture":
        quota = 5 if mode == "pilot" else 100
        require(all(tasks[k][0]["split"] == mode for k in selected), "wrong evaluation split")
        require(all(list(selected.values()).count(c) == quota for c in COHORTS), "cohort quota")
    frozen = digest(canonical({"policy": policy, "selected": doc["selected"],
                              "tasks": [tasks[k][0] for k in sorted(selected)]}))
    require(doc["freeze_sha256"] == frozen, "freeze mismatch")
    runs = {}
    ids = set()
    for run in doc.get("runs", []):
        key, arm = run["task"], run["arm"]
        require(key in selected and arm in ARMS, "unexpected evaluation arm")
        require((key, arm) not in runs and run["id"] not in ids, "duplicate evaluation run")
        require(run["freeze_sha256"] == frozen, "run freeze mismatch")
        ids.add(run["id"])
        require(run["provider"] == ("luna" if arm == "solo" else "luna+amp"), "arm mismatch")
        v = attempts(root, run["attempts"], policy["attempts"], tasks[key][0]["oracle"],
                     {"task": key, "arm": arm, "run": run["id"], "freeze_sha256": frozen,
                      "snapshot": tasks[key][0]["snapshot"]["sha256"]})
        for field in ("cost", "seconds"):
            require(type(run[field]) in (int, float) and 0 <= run[field] < float("inf"),
                    "missing or invalid metering")
        require(run["usage_reconciled"] is True, "unreconciled usage")
        runs[key, arm] = (v, run)
    require(set(runs) == {(k, a) for k in selected for a in ARMS}, "missing paired evidence")
    for task, _ in tasks.values():
        for group in [list(task["controls"].values())] + [r["attempts"] for r in task["screen"]]:
            for row in group:
                require(row["id"] not in attempt_ids, "duplicate attempt evidence")
                attempt_ids.add(row["id"])
    for run in doc.get("runs", []):
        for row in run["attempts"]:
            require(row["id"] not in attempt_ids, "duplicate attempt evidence")
            attempt_ids.add(row["id"])
    return {"screening": counts, "selected": len(selected), "pairs": len(runs) // 2}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("record", type=Path)
    parser.add_argument("--mode", choices=("pilot", "confirm"), required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(validate(args.record.parent, json.loads(args.record.read_text(encoding="utf-8")), args.mode),
                         sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f"invalid record: {exc}\n")


if __name__ == "__main__":
    main()
