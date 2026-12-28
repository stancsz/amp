"""Record an observed local stdout capture failure without redispatching."""
import argparse
import json
from pathlib import Path
import uuid

import bfcl_plan_v2 as p


def recover(root, trace, request, once, output, ident, arm):
    entries, docs, _ = p.b.checked_manifest(root)
    rows = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]
    selected = [r for r in rows if r["id"] == ident and r["arm"] == arm]
    if not selected or not once.is_file():
        raise ValueError("missing trace or local invocation marker")
    entry, docs = entries[ident], docs
    namespace = "recover_" + uuid.uuid4().hex
    history, phase, plan, turn = [], "plan", [], 0
    for step, row in enumerate(selected):
        if row["step"] != step or row["phase"] != phase or row["turn"] != turn:
            raise ValueError("invalid prior ordering")
        if row["packet_sha256"] != p.b.digest(p.packet(entry, docs, turn, history, phase, plan)):
            raise ValueError("prior packet mismatch")
        new_plan, result, phase, done = p.advance(phase, row["source"], entry, docs, namespace)
        if result != row["result"] or row["status"] != "completed":
            raise ValueError("prior result mismatch")
        history.append({"turn": turn, "phase": row["phase"], "action": row["source"], "result": result})
        if new_plan is not None:
            plan = new_plan
        if done:
            turn, phase, plan = turn + 1, "plan", []
    expected = p.packet(entry, docs, turn, history, phase, plan)
    if json.loads(request.read_text(encoding="utf-8")) != expected:
        raise ValueError("pending request mismatch")
    _, result, _, _ = p.advance(phase, "", entry, docs, namespace)
    rows.append({"id": ident, "arm": arm, "step": len(selected), "turn": turn, "phase": phase,
                 "packet_sha256": p.b.digest(expected), "source": "", "result": result,
                 "status": "capture_failed", "receipt": None, "elapsed_ms": None, "exit_code": None,
                 "capture_error": "Windows cp1252 stdout decoding failed"})
    with output.open("x", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("root", "trace", "request", "once", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--arm", choices=("dory", "luna"), required=True)
    a = parser.parse_args()
    recover(a.root, a.trace, a.request, a.once, a.output, a.id, a.arm)
