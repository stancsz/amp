"""Extract selected cases' private grader inputs, never exposed to agents."""
import argparse
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq
from freeze import DATA_SHA, sha
from protocol import validate_selection


def main():
    p = argparse.ArgumentParser()
    p.add_argument("parquet", type=Path)
    p.add_argument("frozen", type=Path)
    p.add_argument("grader", type=Path)
    args = p.parse_args()
    selection = json.loads((args.frozen / "selection.json").read_text(encoding="utf8"))
    validate_selection(selection["ids"], selection["excluded_ids"])
    if sha(args.parquet) != DATA_SHA or sha(args.frozen / "prompts.json") != selection["prompts_sha256"]:
        raise ValueError("frozen input mismatch")
    ids = selection["ids"]
    rows = pq.read_table(args.parquet, filters=[("instance_id", "in", ids)]).to_pylist()
    by_id = {row["instance_id"]: row for row in rows}
    if set(by_id) != set(ids):
        raise ValueError("missing grader rows")
    images = json.loads((args.frozen / "images.json").read_text(encoding="utf8"))["images"]
    if set(images) != set(ids):
        raise ValueError("image mismatch")
    args.grader.mkdir(exist_ok=False, parents=True)
    def save(name, data):
        with (args.grader / name).open("x", encoding="utf8") as f:
            json.dump(data, f, ensure_ascii=False)
    save("dataset.json", [by_id[i] for i in ids])
    save("images.json", {i: images[i]["image"] for i in ids})
    with (args.grader / "gold.jsonl").open("x", encoding="utf8") as f:
        for ident in ids:
            f.write(json.dumps({"instance_id": ident, "model_name_or_path": "gold",
                                "model_patch": by_id[ident]["patch"]}) + "\n")
    print("Private grader inputs prepared for", len(ids), "cases")


if __name__ == "__main__":
    main()
