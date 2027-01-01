"""Offline integration checks for native AMP consultation history."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLI = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "target/debug/amp"

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    archive = root / ".amp/history/consultations.sqlite3"
    env = dict(os.environ, HOME=folder, USERPROFILE=folder, AMP_TELEMETRY="1", AMP_HISTORY="1")
    receipt = root / "receipts.jsonl"
    custom = ["--receipt-file", str(receipt)]

    def invoke(*args, data=None, **overrides):
        return subprocess.run([str(CLI), *args, "--provider", "fake"], input=data,
                              capture_output=True, env={**env, **overrides}, timeout=15)

    decide = ["decide", "Choose", "--options", "A,B", "--why"]
    expected = invoke(*decide, *custom)
    assert expected.returncode == 0 and not archive.parent.exists(), expected.stderr
    archive.parent.mkdir(mode=0o700, parents=True)
    for opt in ({"AMP_HISTORY": "0"}, {"AMP_TELEMETRY": "0"}):
        assert invoke(*decide, *custom, **opt).returncode == 0
    assert invoke(*decide, "--no-telemetry").returncode == 0
    assert not archive.exists()
    result = invoke(*decide, *custom)
    assert result.stdout == expected.stdout and not result.stderr, result.stderr
    assert archive.exists()
    db = sqlite3.connect(archive)
    request, response = db.execute("SELECT request,response FROM consultations").fetchone()
    assert json.loads(request)["goal"] == "Choose"
    assert json.loads(response)["contribution"]["option_id"] == "A"
    assert json.loads(response)["receipt"] == json.loads(receipt.read_bytes().splitlines()[-1])
    packet = dict(schema_version=1, operation="ask", goal="hidden example sk-" + "x"*30,
                  evidence=[], constraints=[], payload={})
    data = json.dumps(packet).encode()
    file = root / "request.json"
    file.write_bytes(data)
    for source, flags in [("-", []), (str(file), custom)]:
        result = invoke("run", "--request", source, *flags, data=data if source == "-" else None)
        assert result.returncode == 0 and not result.stderr, (result.stderr, result.stdout)
        response = json.loads(result.stdout)
        row = db.execute("SELECT question,output_source FROM history WHERE receipt_id=?",
                         (response["receipt_id"],)).fetchone()
        assert row == ("hidden example [redacted]", "rust"), row
    telemetry = (root / ".amp/telemetry.jsonl").read_bytes()
    assert len(telemetry.splitlines()) == 1 and b"hidden example" not in telemetry
    failed = invoke(*decide, *custom, "--fixture", "failed", "--json")
    assert failed.returncode == 5 and json.loads(failed.stdout)["status"] == "failed"
    assert db.execute("SELECT count(*) FROM history WHERE outcome='failed' AND answer IS NULL").fetchone()[0] == 1
    rejected = invoke("run", "--request", "-", *custom, data=b"invalid")
    assert rejected.returncode != 0
    assert db.execute("SELECT count(*),count(request) FROM consultations").fetchone() == (5, 4)
    db.close()
    before = len(receipt.read_bytes().splitlines())
    other = root / "other"
    (other / ".amp/history").mkdir(mode=0o700, parents=True)
    (other / ".amp/history/consultations.sqlite3").mkdir()
    failed = invoke(*decide, *custom, HOME=str(other), USERPROFILE=str(other))
    assert failed.stdout == expected.stdout and failed.returncode == 0
    assert b"history_write_failed" in failed.stderr
    assert len(receipt.read_bytes().splitlines()) == before + 1
print("Consultation history checks passed")
