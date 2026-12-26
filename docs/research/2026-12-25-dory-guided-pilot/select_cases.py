"""Select fresh development cases from pinned public SWE-bench metadata."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

import pyarrow.parquet as pq

PATTERN = re.compile(r"[a-zA-Z0-9_-]+__[a-zA-Z0-9_-]+-\d+")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("parquet", type=Path)
    p.add_argument("prior", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    if hashlib.sha256(a.parquet.read_bytes()).hexdigest() != "a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd":
        raise ValueError("dataset digest mismatch")
    excluded = set()
    for root, dirs, files in os.walk(a.prior):
        dirs[:] = [d for d in dirs if d not in {"venv", "target", "cuda", "build-cuda", "node_modules"}]
        for name in files:
            excluded.update(PATTERN.findall(name))
            if name in {"prompts.json", "eligible-prompts.json", "ids.json", "frozen-selection.json",
                        "frozen-selection-v2.json", "eligible-prompts.json", "manifest.json", "protocol.json"}:
                path = Path(root) / name
                if path.stat().st_size < 5_000_000:
                    excluded.update(PATTERN.findall(path.read_text(encoding="utf-8-sig", errors="replace")))
    for path in Path("docs/research").glob("2026-12-25-dory-*/*.json"):
        excluded.update(PATTERN.findall(path.read_text(encoding="utf-8-sig", errors="replace")))
    rows = pq.read_table(a.parquet, columns=["repo", "instance_id"]).to_pylist()
    def rank(row):
        return hashlib.sha256(("amp-guided-pilot-v1:" + row["instance_id"]).encode()).hexdigest()
    ids = [min((r for r in rows if r["repo"] == repo and r["instance_id"] not in excluded),
               key=rank)["instance_id"] for repo in ("pytest-dev/pytest", "sympy/sympy", "sphinx-doc/sphinx")]
    a.output.mkdir(exist_ok=False)
    chosen = {r["instance_id"]: r for r in pq.read_table(a.parquet).to_pylist() if r["instance_id"] in ids}
    def save(name, data):
        (a.output / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    save("prompts.json", [{k: chosen[i][k] for k in ("instance_id", "repo", "base_commit", "problem_statement")} for i in ids])
    save("grader-dataset.json", [chosen[i] for i in ids])
    with (a.output / "gold.jsonl").open("x", encoding="utf8") as f:
        for i in ids:
            f.write(json.dumps({"instance_id": i, "model_name_or_path": "gold", "model_patch": chosen[i]["patch"]}) + "\n")
    save("selection.json", {"ids": ids, "excluded_count": len(excluded), "salt": "amp-guided-pilot-v1"})
    print("Selected", ids, flush=True)
    images = {}
    for i in ids:
        tag = "swebench/sweb.eval.x86_64." + i.replace("__", "_1776_") + ":latest"
        subprocess.run(["docker", "pull", tag], check=True, stdout=subprocess.DEVNULL)
        digest = subprocess.check_output(["docker", "image", "inspect", "--format", "{{index .RepoDigests 0}}", tag],
                                         text=True, encoding="utf8").strip()
        if not digest.startswith(tag.removesuffix(":latest") + "@sha256:"):
            raise ValueError("image identity mismatch")
        images[i] = digest
    save("images.json", images)


if __name__ == "__main__":
    main()
