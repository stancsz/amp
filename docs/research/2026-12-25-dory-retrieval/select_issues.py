"""Deterministically select fresh issues using only public dataset metadata."""
import hashlib
import json
from pathlib import Path
import sys
import pyarrow.parquet as pq

source = Path(sys.argv[1])
assert hashlib.sha256(source.read_bytes()).hexdigest() == "a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd"
excluded = set(json.loads(Path(sys.argv[2]).read_text(encoding="utf8"))["selected"])
excluded.update(json.loads(Path(sys.argv[3]).read_text(encoding="utf8"))["selection"])
excluded.update(["pallets__flask-5014", "sympy__sympy-23534", "pytest-dev__pytest-5809", "psf__requests-2317"])
rows = pq.read_table(source, columns=["repo", "instance_id"]).to_pylist()
def rank(row):
    return hashlib.sha256(("amp-retrieval-dev-v1:" + row["instance_id"]).encode()).hexdigest()
selected = [min((r for r in rows if r["repo"] == repo and r["instance_id"] not in excluded), key=rank)["instance_id"]
            for repo in ("pytest-dev/pytest", "sympy/sympy", "sphinx-doc/sphinx", "matplotlib/matplotlib")]
print(json.dumps({"selected": selected}, indent=2))

