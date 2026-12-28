"""Replay and compare identical development IDs; never invokes a model."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import typed_controller as t
from typed_controller import b


def baseline_metrics(root, path):
    entries, docs, manifest = b.checked_manifest(root)
    groups = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        key = row["id"], row["arm"]
        if key[0] not in manifest["dev"][7:] or key[1] not in b.ARMS:
            raise ValueError("unexpected baseline case")
        groups.setdefault(key, []).append(row)
    metrics = {}
    for key, rows in groups.items():
        seen, count, repeats = set(), 0, 0
        for row in rows:
            try:
                calls = b.decode(row["source"], b.schemas(entries[key[0]], docs)) if row["source"] else []
            except (ValueError, TypeError, KeyError):
                calls = []
            for call in calls or []:
                count += 1
                repeats += call in seen
                seen.add(call)
        metrics[key] = {"calls": len(rows), "tool_calls": count, "repeats": repeats,
                        "rejected": None, "elapsed_ms": sum(r["elapsed_ms"] for r in rows)}
    return metrics


def compare(root, baseline, alternate):
    _, _, manifest = b.checked_manifest(root)
    ids = manifest["dev"][7:]
    expected = {(i, a) for i in ids for a in b.ARMS}
    first = b.replay(SimpleNamespace(root=root, trace=[baseline]))
    second, typed_metrics = t.replay(root, alternate)
    base_metrics = baseline_metrics(root, baseline)
    if any(set(x) != expected for x in (first, second, base_metrics, typed_metrics)):
        raise ValueError("requires the same five paired development cases")
    result = {"selection": ids, "arms": {}}
    for arm in b.ARMS:
        item = {}
        for name, scores, metrics in (("baseline", first, base_metrics), ("typed", second, typed_metrics)):
            item[name] = {"solved": sum(scores[i, arm] for i in ids),
                          **{field: sum(metrics[i, arm][field] for i in ids)
                             for field in ("calls", "tool_calls", "repeats", "elapsed_ms")}}
            item[name]["rejected"] = None if name == "baseline" else sum(metrics[i, arm]["rejected"] for i in ids)
        item["typed_only"] = sum(second[i, arm] and not first[i, arm] for i in ids)
        item["baseline_only"] = sum(first[i, arm] and not second[i, arm] for i in ids)
        item["cases"] = [{"id": i, "baseline_solved": first[i, arm], "typed_solved": second[i, arm],
                          "baseline_metrics": base_metrics[i, arm], "typed_metrics": typed_metrics[i, arm]} for i in ids]
        result["arms"][arm] = item
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("root", "baseline", "alternate"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    result = json.dumps(compare(args.root, args.baseline, args.alternate), indent=2) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            f.write(result)
    else:
        print(result)
