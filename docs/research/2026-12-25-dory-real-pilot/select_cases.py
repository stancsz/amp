"""Select three previously unused development cases by hash rank and pin their public images."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import pyarrow.parquet as pq

source, output = map(Path, sys.argv[1:])
assert hashlib.sha256(source.read_bytes()).hexdigest() == "a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd"
excluded = set()
for f in Path("docs/research").glob("2026-12-25-dory-*/*.json"):
    excluded.update(re.findall(r"[a-zA-Z0-9_-]+__[a-zA-Z0-9_-]+-\d+", f.read_text(encoding="utf8")))
images = subprocess.check_output(["docker", "image", "ls", "--digests", "--format",
    "{{.Repository}}@{{.Digest}}"], text=True, encoding="utf8").splitlines()
available = {x.split("@")[0]: x for x in images if "@sha256:" in x}
metadata = pq.read_table(source, columns=["repo", "instance_id"]).to_pylist()
def image_tag(ident):
    return "swebench/sweb.eval.x86_64." + ident.replace("__", "_1776_")
def rank(row):
    return hashlib.sha256(("amp-real-dory-dev-v1:" + row["instance_id"]).encode()).hexdigest()
ids = []
for repo in ("pytest-dev/pytest", "sympy/sympy", "sphinx-doc/sphinx"):
    pool = [r for r in metadata if r["repo"] == repo and r["instance_id"] not in excluded
            ]
    ids.append(min(pool, key=rank)["instance_id"])
rows = [r for r in pq.read_table(source).to_pylist() if r["instance_id"] in ids]
by_id = {r["instance_id"]: r for r in rows}
ordered = [by_id[i] for i in ids]
def save(name, obj):
    with (output / name).open("x", encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False)
print("Selected:", json.dumps(ids), flush=True)
save("prompts.json", [{k: r[k] for k in ("instance_id", "repo", "base_commit", "problem_statement")} for r in ordered])
save("grader-dataset.json", ordered)
for ident in ids:
    tag = image_tag(ident) + ":latest"
    subprocess.run(["docker", "pull", tag], check=True, stdout=sys.stderr)
    digest = subprocess.check_output(["docker", "image", "inspect", "--format", "{{index .RepoDigests 0}}", tag],
                                     text=True, encoding="utf8").strip()
    if not digest.startswith(image_tag(ident) + "@sha256:"):
        raise ValueError("unexpected image digest")
    available[image_tag(ident)] = digest
save("images.json", {i: available[image_tag(i)] for i in ids})
with (output / "gold.jsonl").open("x", encoding="utf8") as f:
    for r in ordered:
        f.write(json.dumps({"instance_id": r["instance_id"], "model_name_or_path": "gold",
                            "model_patch": r["patch"]}) + "\n")
print(json.dumps(ids))

