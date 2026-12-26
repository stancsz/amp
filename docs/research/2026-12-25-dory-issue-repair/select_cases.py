"""Recreate the frozen selection from the pinned SWE-bench parquet metadata only."""
import argparse
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

SHA256 = "a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd"


def rank(rows, prefix):
    return sorted(rows, key=lambda x: hashlib.sha256((prefix + x["instance_id"]).encode()).hexdigest())


def select(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError("dataset hash mismatch")
    rows = pq.read_table(path, columns=["repo", "instance_id"]).to_pylist()
    dev = [rank([x for x in rows if x["repo"] == repo], "amp-swe-dev-v1:")[0]["instance_id"]
           for repo in ("pallets/flask", "sympy/sympy", "pytest-dev/pytest")]
    excluded = rank([x for x in rows if x["repo"] == "psf/requests"], "amp-swe-dev-v1:")[0]["instance_id"]
    pool = [x for x in rows if x["instance_id"] not in dev + [excluded]
            and x["repo"] in ("psf/requests", "sympy/sympy", "sphinx-doc/sphinx")]
    confirmation = [x["instance_id"] for x in rank(pool, "amp-swe-confirm-v1:")[:15]]
    return {"dev": dev, "excluded_infrastructure": [excluded], "confirmation": confirmation}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("parquet", type=Path)
    print(json.dumps(select(p.parse_args().parquet), indent=2))
