"""Summarize the official reports from the two partial-grading passes."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("base", type=Path)
    args = p.parse_args()
    reports = {}
    for version in ("v2", "v3"):
        folder = args.base / ("partial-grade-" + version)
        for path in sorted(folder.glob("*.json")):
            arm = path.name.split(".")[0]
            if arm not in ("dory", "luna"):
                continue
            record = json.loads(path.read_text(encoding="utf8"))
            reports[version + "/" + arm] = {
                k: record[k] for k in ("submitted_ids", "resolved_ids", "unresolved_ids",
                                       "empty_patch_ids", "error_ids", "incomplete_ids")
            }
            reports[version + "/" + arm]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
