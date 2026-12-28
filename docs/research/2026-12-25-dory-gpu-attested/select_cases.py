"""Select fresh public SWE-bench issues without reading solutions into prompts."""
import hashlib
import json
from pathlib import Path
import re
import sys
import pyarrow.parquet as pq

source = Path(sys.argv[1])
assert hashlib.sha256(source.read_bytes()).hexdigest() == "a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd"
excluded = set()
for f in Path("docs/research").glob("2026-12-25-dory-*/*.json"):
    excluded.update(re.findall(r"[a-zA-Z0-9_-]+__[a-zA-Z0-9_-]+-\d+", f.read_text(encoding="utf8")))
rows = pq.read_table(source, columns=["repo", "instance_id"]).to_pylist()
def rank(row):
    return hashlib.sha256(("amp-gpu-attested-dev-v1:" + row["instance_id"]).encode()).hexdigest()
selected = [min((r for r in rows if r["repo"] == repo and r["instance_id"] not in excluded), key=rank)["instance_id"]
            for repo in ("pytest-dev/pytest", "sympy/sympy", "sphinx-doc/sphinx")]
print(json.dumps({"selected": selected}, indent=2))
