"""Apply the frozen read rule to separate historical issue-confirmation traces."""
import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "read_rule", HERE.parent / "2026-12-25-dory-read-canonicalization/replay.py")
rule = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rule)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("private", type=Path)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    root = args.private / "issue-repair/confirmation"
    protocol = json.loads((HERE.parent / "2026-12-25-dory-issue-confirmation/protocol.json").read_text(encoding="utf8"))
    prompts = json.loads((root / "eligible-prompts.json").read_text(encoding="utf8"))
    assert [p["instance_id"] for p in prompts] == protocol["eligible"]
    result = {}
    for issue in prompts:
        ident = issue["instance_id"]
        inventory = root / (ident + "-base-inventory.json")
        if args.collect:
            files = rule.inventory(protocol["images"][ident], issue["base_commit"])
            with inventory.open("x", encoding="utf8") as f:
                json.dump({"commit": issue["base_commit"], "files": files}, f)
        raw = inventory.read_bytes()
        data = json.loads(raw)
        assert data["commit"] == issue["base_commit"]
        files = set(data["files"])
        traces = {}
        for arm in ("dory", "luna"):
            trace = root / "runs" / (ident + "-" + arm) / "trace.jsonl"
            rows = [json.loads(line) for line in trace.read_text(encoding="utf8").splitlines()]
            traces[arm] = (rule.digest(trace.read_bytes()), rows)
        case = {"inventory_sha256": rule.digest(raw)}
        for arm in ("dory", "luna"):
            trace_hash, rows = traces[arm]
            other = traces["luna" if arm == "dory" else "dory"][1]
            observed = {r["action"].get("path") for r in other
                        if r["action"].get("op") == "read" and "text" in r["result"]}
            counts = Counter(missing=0, routed=0, unresolved=0, corroborated=0, unverified=0)
            routes = set()
            for row in rows:
                action, result_row = row["action"], row["result"]
                if action.get("op") != "read" or result_row.get("error") != "FileNotFoundError":
                    continue
                counts["missing"] += 1
                candidate = rule.route(action, result_row, files)
                if candidate is None:
                    counts["unresolved"] += 1
                else:
                    counts["routed"] += 1
                    counts["corroborated" if candidate in observed else "unverified"] += 1
                    routes.add((action["path"], candidate))
            case[arm] = {"trace_sha256": trace_hash, "counts": dict(counts),
                         "distinct_routes": len(routes),
                         "route_pairs": sorted(routes)}
        result[ident] = case
    totals = {}
    for arm in ("dory", "luna"):
        total = Counter()
        for case in result.values():
            total.update(case[arm]["counts"])
            total["distinct_routes"] += case[arm]["distinct_routes"]
        totals[arm] = dict(total)
    print(json.dumps({"cases": result, "totals": totals,
        "limitations": "Historical confirmation was consumed for model evaluation. These traces were not used to select this rule, but are not fresh model confirmation. Cross-arm reads do not establish intent."}, indent=2))


if __name__ == "__main__":
    main()
