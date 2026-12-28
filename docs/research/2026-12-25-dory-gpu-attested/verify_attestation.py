"""Verify GPU and provider evidence without issuing model requests."""
import hashlib
from datetime import datetime
import json
from pathlib import Path
import sys

private = Path(sys.argv[1])
here = Path(__file__).resolve().parent
protocol = json.loads((here / "protocol.json").read_text(encoding="utf8"))
for name, digest in protocol["files"].items():
    assert hashlib.sha256((here / name).read_bytes()).hexdigest() == digest, name
log = (private / "server.log").read_text(encoding="utf-8-sig")
for phrase in ("using device CUDA0", "offloaded 37/37 layers to GPU",
               "CUDA0 KV buffer size", "Flash Attention enabled"):
    assert phrase in log, phrase
def lines(path):
    rows = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    return rows
samples = lines(private / "gpu-process.jsonl")
receipts = lines(private / "adapter-attested.log")
assert samples and receipts
assert all(r["route"] == "http://127.0.0.1:18080/v1/chat/completions" for r in receipts)
assert all(protocol["runtime"]["gguf_sha256"] in (r["response_model"] or "") for r in receipts)
assert all(len(r["request_sha256"]) == 64 for r in receipts)
assert all(s["listed"] for s in samples)
assert len({s["pid"] for s in samples}) == 1
def timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
times = [timestamp(s["utc"]) for s in samples]
response_times = [timestamp(r["utc"]) for r in receipts]
assert min(times) < min(response_times) and max(times) > max(response_times)
nearest = max(min(abs((r-s).total_seconds()) for s in times) for r in response_times)
assert nearest < 10
dory_completed = luna_completed = 0
for trace in (private / "runs").glob("*-*/trace.jsonl"):
    arm = trace.parent.name.rsplit("-", 1)[-1]
    for row in lines(trace):
        if row["status"] != "completed":
            continue
        assert row["receipt"]["dispatch_count"] == 1
        assert row["receipt"]["synthetic"] is False
        expected = "dory2:bf16" if arm == "dory" else "gpt-6-luna"
        assert row["receipt"]["served_model"] == expected
        assert row["receipt"]["provider"] == ("ollama" if arm == "dory" else "codex")
        if arm == "dory":
            dory_completed += 1
        else:
            luna_completed += 1
assert len(receipts) == dory_completed
print(json.dumps({"dory_completed_receipts": dory_completed,
                  "luna_completed_receipts": luna_completed,
                  "gpu_samples": len(samples),
                  "gpu_samples_listed": sum(bool(r["listed"]) for r in samples),
                  "max_response_to_nearest_gpu_sample_s": round(nearest, 3),
                  "remote_hardware": "unavailable"}, indent=2))
