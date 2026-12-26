"""Aggregate a private replay without publishing raw model traces."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys

from replay import digest

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("private", type=Path)
    args = parser.parse_args()
    raw = subprocess.check_output([sys.executable, "-B", str(HERE / "replay.py"), str(args.private)])
    data = json.loads(raw)
    groups = defaultdict(Counter)
    examples = []
    for key, item in data.items():
        study, ident, label = key.split("/")
        arm = label.split("-")[-1]
        mode = label[:-len(arm)].rstrip("-") or "baseline"
        group = groups[study + "/" + mode + "/" + arm]
        group.update(item["counts"])
        group["unverified_corrections"] += 0
        group["corroborated_by_other_arm"] += 0
        other = label[:-len(arm)] + ("luna" if arm == "dory" else "dory")
        trace = args.private / study / "runs" / (ident + "-" + other) / "trace.jsonl"
        rows = [json.loads(line) for line in trace.read_text(encoding="utf8").splitlines()]
        observed = {r["action"].get("path") for r in rows
                    if r["action"].get("op") == "read" and "text" in r["result"]}
        for correction in item["routes"]:
            if correction["candidate"] in observed:
                group["corroborated_by_other_arm"] += 1
            else:
                group["unverified_corrections"] += 1
        for requested, candidate in sorted({(r["requested"], r["candidate"]) for r in item["routes"]}):
            examples.append({"study": study, "issue": ident, "arm": label,
                             "requested": requested, "candidate": candidate,
                             "other_arm_read_success": candidate in observed})
    print(json.dumps({"groups": dict(groups), "examples": examples,
                      "true_and_false_intent_labels": "Unavailable. Cross-arm successful reads corroborate candidate existence and plausibility only.",
                      "replay_sha256": digest(raw),
                      "interpretation": "Corroboration is a successful read by the other arm, not proof of intent. No verified false correction is not proof of zero false corrections."}, indent=2))


if __name__ == "__main__":
    main()
