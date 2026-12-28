"""Summarize recorded calls after the stopped pilot without grading or dispatch."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
protocol = json.loads((Path(__file__).parent / "protocol.json").read_text(encoding="utf8"))
events = [json.loads(s) for s in (root / "dory-events.jsonl").read_text(encoding="utf8").splitlines()]
out = {}
for ident in protocol["eligible"]:
    for arm in ("dory", "luna"):
        folder = root / (ident + "-" + arm)
        rows = [json.loads(s) for s in (folder / "trace.jsonl").read_text(encoding="utf8").splitlines()]
        actions = [json.dumps(r["action"], sort_keys=True) for r in rows if r["action"]]
        patch = folder / "patch.diff"
        out[ident + "/" + arm] = {
            "calls": len(rows), "completed_calls": sum(r["status"] == "completed" for r in rows),
            "failed_calls": sum(r["status"] != "completed" for r in rows),
            "last_status": rows[-1]["status"], "last_action": rows[-1]["action"].get("op"),
            "repeated_actions": len(actions) - len(set(actions)),
            "tool_errors": sum(isinstance(r["result"], dict) and "error" in r["result"] for r in rows),
            "amp_elapsed_ms": sum(r["elapsed_ms"] for r in rows),
            "patch_sha256": hashlib.sha256(patch.read_bytes()).hexdigest() if patch.exists() else None,
            "patch_saved": patch.exists(), "grade": "not_run"}
        if arm == "dory":
            ev = [e for e in events if e["case"] == ident]
            assert len(ev) == len(rows)
            assert all(e["model"] == "9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17"
                       and e["route"] == "http://127.0.0.1:18080/v1/chat/completions" for e in ev)
print(json.dumps({"status": "stopped_after_failed_luna_dispatch", "cases": out,
    "dory_runtime_events": len(events), "official_grades": "unavailable",
    "full_wall_time": "unavailable", "remote_hardware": "unavailable"}, indent=2))
