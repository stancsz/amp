"""Validate saved evidence and prepare official grader predictions without inference."""
import argparse
import json
from pathlib import Path

from protocol import ARMS, CALLS, TOTAL, digest, validate_identity, validate_selection
from freeze import sha
from token_check import CONTEXT, OUTPUT, MARGIN
import amp_guidance
import prior_budget
import run as runner


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def prepare(frozen, run, output):
    selection = read(frozen / "selection.json")
    ids = selection["ids"]
    validate_selection(ids, selection["excluded_ids"])
    manifest = read(run / "run.json")
    prior = prior_budget.verify(manifest["prior_run"]) if manifest.get("prior_run") else {}
    if manifest.get("prior_reserved_calls", 0) != sum(prior.values()):
        raise ValueError("prior budget mismatch")
    if manifest["frozen_selection_sha"] != sha(frozen / "selection.json"):
        raise ValueError("selection changed")
    if manifest["images_sha"] != sha(frozen / "images.json"):
        raise ValueError("images changed")
    if selection["prompts_sha256"] != sha(frozen / "prompts.json"):
        raise ValueError("prompts changed")
    issues = {i["instance_id"]: i for i in read(frozen / "prompts.json")}
    event_path = run / "events.jsonl"
    events = [json.loads(line) for line in event_path.read_text(encoding="utf8").splitlines()] if event_path.exists() else []
    indexed = {}
    for event in events:
        key = tuple(event[k] for k in ("run", "case", "arm", "step"))
        if key in indexed or key[0] != manifest["run"] or key[1] not in ids or key[2] not in ARMS:
            raise ValueError("duplicate or foreign event")
        indexed[key] = event
    predictions = {arm: [] for arm in ARMS}
    groups, total, expected_events = [], 0, set()
    for case in ids:
        for arm in ARMS:
            directory = run / (case + "-" + arm)
            if not (directory / "outcome.json").exists():
                groups.append({"case": case, "arm": arm, "status": "missing"})
                continue
            outcome = read(directory / "outcome.json")
            if (outcome["run"], outcome["case"], outcome["arm"]) != (manifest["run"], case, arm):
                raise ValueError("outcome binding mismatch")
            count = outcome["calls"]
            if type(count) is not int or not 0 <= count <= prior_budget.new_limit(case, arm, prior):
                raise ValueError("call limit exceeded")
            total += count
            trace = directory / "trace.jsonl"
            patch = directory / "patch.diff"
            if not patch.exists() and outcome["outcome"].startswith("infrastructure"):
                groups.append({"case": case, "arm": arm, "status": outcome["outcome"], "calls": count})
                continue
            if not patch.exists() or sha(patch) != outcome["patch_sha"]:
                raise ValueError("patch digest mismatch")
            if not trace.exists() or sha(trace) != outcome["trace_sha"]:
                raise ValueError("trace digest mismatch")
            rows = [json.loads(line) for line in trace.read_text(encoding="utf8").splitlines()]
            if len(rows) > count:
                raise ValueError("trace exceeds dispatch count")
            history = []
            for step, row in enumerate(rows):
                ctx = row["context"]
                if (ctx["run"], ctx["case"], ctx["arm"], ctx["step"]) != (manifest["run"], case, arm, step):
                    raise ValueError("trace binding mismatch")
                if row["prompt_tokens"] + OUTPUT + MARGIN > CONTEXT:
                    raise ValueError("context bound exceeded")
                key = (manifest["run"], case, arm, step)
                packet = runner.base_packet(issues[case], history)
                if arm == "amp":
                    packet = amp_guidance.enabled(packet)
                if digest(packet) != ctx["packet_sha"]:
                    raise ValueError("reconstructed packet mismatch")
                validate_identity(indexed[key], *key, ctx["packet_sha"])
                expected_events.add(key)
                history.append(row)
            diff = patch.read_text(encoding="utf8")
            predictions[arm].append({"instance_id": case, "model_name_or_path": arm,
                                     "model_patch": diff})
            groups.append({"case": case, "arm": arm, "status": outcome["outcome"],
                           "calls": count, "verified_calls": len(rows), "empty_patch": not bool(diff.strip())})
    if total + sum(prior.values()) > TOTAL:
        raise ValueError("total call limit exceeded")
    if set(indexed) != expected_events:
        raise ValueError("orphan runtime events")
    output.mkdir(exist_ok=False, parents=True)
    for arm, rows in predictions.items():
        with (output / (arm + ".jsonl")).open("x", encoding="utf8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (output / "reconciliation.json").open("x", encoding="utf8") as f:
        json.dump({"run": manifest["run"], "calls": total, "prior_reserved_calls": sum(prior.values()),
                   "groups": groups}, f, indent=2)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("frozen", type=Path)
    p.add_argument("run", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    prepare(args.frozen, args.run, args.output)
