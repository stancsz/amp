"""Freeze development inputs using the pinned public dataset and historical metadata.

Only identifier metadata is inspected for previous runs. This does not authorize
inference, and the private grader data must never be mounted into agent containers.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

import pyarrow.parquet as pq
from protocol import CASES, validate_selection

DATA_SHA = "a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd"
REVISION = "c104f840cc67f8b6eec6f759ebc8b2693d585d4a"
ID_PATTERN = re.compile(r"[a-zA-Z0-9_-]+__[a-zA-Z0-9_-]+-\d+")
RESEARCH = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory():
    paths = sorted(set(RESEARCH.glob("*dory*/protocol.json")) |
                   set(RESEARCH.glob("*dory*/selection.json")))
    excluded, sources = set(), {}
    for path in paths:
        excluded.update(ID_PATTERN.findall(path.read_text(encoding="utf-8-sig")))
        sources[str(path.relative_to(RESEARCH))] = sha(path)
    confirmation = RESEARCH / "2026-12-25-dory-issue-confirmation/protocol.json"
    if not ID_PATTERN.findall(confirmation.read_text(encoding="utf-8-sig")):
        raise ValueError("confirmation identifiers unavailable")
    return excluded, sources


def save(path, value):
    with path.open("x", encoding="utf8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("parquet", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if sha(args.parquet) != DATA_SHA:
        raise ValueError("dataset digest mismatch")
    excluded, sources = inventory()
    rows = pq.read_table(args.parquet, columns=["instance_id", "repo", "base_commit", "problem_statement"]).to_pylist()
    candidates = [r for r in rows if r["instance_id"] not in excluded]
    candidates.sort(key=lambda r: hashlib.sha256(("amp-dory-ablation-v1:" + r["instance_id"]).encode()).hexdigest())
    selected = candidates[:CASES]
    ids = [r["instance_id"] for r in selected]
    validate_selection(ids, excluded)
    args.output.mkdir(exist_ok=False, parents=True)
    save(args.output / "prompts.json", selected)
    save(args.output / "selection.json", {"ids": ids, "excluded_ids": sorted(excluded),
         "sources": sources, "dataset_sha256": DATA_SHA, "dataset_revision": REVISION,
         "prompts_sha256": sha(args.output / "prompts.json"),
         "method": "SHA256 amp-dory-ablation-v1:<instance_id>; first 30 after exclusions"})
    print(f"Frozen {len(ids)} cases; excluded {len(excluded)} historical identifiers")


if __name__ == "__main__":
    main()
