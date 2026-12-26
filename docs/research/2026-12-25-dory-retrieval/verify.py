"""Read-only verification of frozen sources, trace packets and official scores."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-25-dory-issue-repair"))
import repair
import score
import retrieve

def sha(data):
    return hashlib.sha256(data).hexdigest()

private = Path(sys.argv[1])
protocol = json.loads((HERE / "protocol.json").read_text(encoding="utf8"))
for name, digest in protocol["files"].items():
    assert sha((HERE / name).read_bytes()) == digest, name
prompt_bytes = (private / "eligible-prompts.json").read_bytes()
assert sha(prompt_bytes) == protocol["prompts_sha256"]
issues = json.loads(prompt_bytes)
assert [i["instance_id"] for i in issues] == protocol["eligible"]
calls = groups = 0
preflight = json.loads((HERE / "preflight.json").read_text(encoding="utf8"))
for mode, arm in protocol["order"]:
    label = mode + "-" + arm
    for issue in issues:
        ident = issue["instance_id"]
        group = private / "runs" / (ident + "-" + label)
        marker = json.loads((group / "complete.json").read_text(encoding="utf8"))
        raw = (group / "trace.jsonl").read_bytes()
        patch = (group / "work" / (ident + "-" + arm) / "patch.diff").read_bytes()
        assert sha(raw) == marker["trace"] and sha(patch) == marker["patch"]
        history = []
        replay_issue = issue
        if mode == "retrieval":
            raw_context = (group / "retrieval.json").read_bytes()
            assert sha(raw_context) == marker["retrieval"]
            context = json.loads(raw_context)
            canonical = (json.dumps(context, ensure_ascii=True) + "\n").encode()
            assert sha(canonical) == preflight[ident]["sha256"]
            replay_issue = retrieve.augment(issue, context)
        rows = [json.loads(line) for line in raw.decode().splitlines()]
        for step, row in enumerate(rows):
            assert row["step"] == step
            assert row["packet_sha256"] == repair.fingerprint(repair.prompt(replay_issue, history))
            if row["status"] == "completed":
                receipt = row["receipt"]
                assert receipt["dispatch_count"] == 1 and receipt["synthetic"] is False
                assert receipt["served_model"] == repair.ARMS[arm][1]
                history.append(row)
            else:
                assert step == len(rows)-1
        calls += len(rows)
        groups += 1
out = io.StringIO()
with contextlib.redirect_stdout(out):
    score.summarize(protocol, private)
actual = json.loads(out.getvalue())
expected = json.loads((HERE / "results.json").read_text(encoding="utf8"))
assert actual == expected
print(json.dumps({"verified_conditions": groups, "verified_calls": calls,
                  "frozen_files": len(protocol["files"]), "official_summary_matches": True}, indent=2))
