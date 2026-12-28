"""Classify completed pilot failures using official checker categories."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from types import SimpleNamespace
import uuid

import bfcl_harness as b


def classify(root, trace):
    entries, docs, manifest = b.checked_manifest(root)
    scores = b.replay(SimpleNamespace(root=root, trace=[trace]))
    ids = manifest["heldout"][:manifest["pilot_count"]]
    if set(scores) != {(i, a) for i in ids for a in b.ARMS}:
        raise ValueError("requires complete pilot")
    from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_checker import (
        multi_turn_checker, multi_turn_irrelevance_checker)
    gold_path = root / "bfcl_eval/data/possible_answer/BFCL_v4_multi_turn_base.json"
    gold = {}
    with gold_path.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row["id"] in ids:
                gold[row["id"]] = row["ground_truth"]
    groups = defaultdict(list)
    for line in trace.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        groups[row["id"], row["arm"]].append(row)
    result = {}
    for arm in b.ARMS:
        counts = Counter()
        for ident in ids:
            rows, entry = groups[ident, arm], entries[ident]
            if scores[ident, arm]:
                counts["passed"] += 1
                continue
            turns = [[] for _ in entry["question"]]
            last_done = False
            for row in rows:
                try:
                    calls = b.decode(row["source"], b.schemas(entry, docs)) if row["source"] else []
                except (ValueError, TypeError, KeyError):
                    calls = []
                if calls:
                    turns[row["turn"]].append(calls)
                last_done = calls is None and row["turn"] == len(turns) - 1
            if not last_done:
                counts["incomplete"] += 1
                continue
            ns = "classify_" + uuid.uuid4().hex
            checked = multi_turn_checker(turns, gold[ident], entry, "multi_turn_base", ns)
            if checked["valid"]:
                checked = multi_turn_irrelevance_checker(turns, gold[ident])
            counts[checked.get("error_type", "unclassified")] += 1
        result[arm] = dict(counts)
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--trace", type=Path, required=True)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    data = json.dumps(classify(a.root, a.trace), indent=2)
    if a.output:
        with a.output.open("x", encoding="utf-8") as f:
            f.write(data + "\n")
    else:
        print(data)


if __name__ == "__main__":
    main()
