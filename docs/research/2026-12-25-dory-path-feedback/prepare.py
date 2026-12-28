"""Prepare isolated prompts and gold controls from the pinned public dataset."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import pyarrow.parquet as pq

dataset, private = map(Path, sys.argv[1:])
selected = ["psf__requests-1724", "pytest-dev__pytest-5262",
            "sympy__sympy-18189", "sphinx-doc__sphinx-8593"]
rows = pq.read_table(dataset, columns=["instance_id", "repo", "base_commit",
                                      "problem_statement", "patch"]).to_pylist()
by_id = {r["instance_id"]: r for r in rows}
images, prompts, gold = {}, [], []
for ident in selected:
    tag = "swebench/sweb.eval.x86_64." + ident.replace("__", "_1776_")
    data = json.loads(subprocess.check_output(["docker", "image", "inspect", tag], encoding="utf8"))[0]
    images[ident] = next(d for d in data["RepoDigests"] if d.startswith(tag + "@"))
    row = by_id[ident]
    prompts.append({k: row[k] for k in ("instance_id", "repo", "base_commit", "problem_statement")})
    gold.append({"instance_id": ident, "model_name_or_path": "gold", "model_patch": row["patch"]})
with (private / "prompts.json").open("x", encoding="utf8") as f:
    json.dump(prompts, f)
with (private / "gold.jsonl").open("x", encoding="utf8") as f:
    for row in gold:
        f.write(json.dumps(row) + "\n")
with (private / "images.json").open("x", encoding="utf8") as f:
    json.dump({"images": images}, f, indent=2)
print("Prepared", len(selected), "isolated controls")
# Only the separate official grader receives this file.
full = pq.read_table(dataset).to_pylist()
with (private / "grader-dataset.json").open("x", encoding="utf8") as f:
    json.dump([r for r in full if r["instance_id"] in selected], f)
