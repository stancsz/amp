"""Offline integration checks with the Rust CLI and its synthetic provider."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from consultation_history import connect, encode, save

CLI = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "target/debug/amp"
DRIVER = """import os,sys
from pathlib import Path
from consultation_history import launch
sys.exit(launch(sys.argv[1], sys.argv[3:], os.environ, Path(sys.argv[2])))
"""

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    archive = root / "test.sqlite3"
    env = dict(os.environ, HOME=folder, USERPROFILE=folder, AMP_TELEMETRY="1", AMP_HISTORY="1")
    receipt = root / "receipts.jsonl"
    flags = ["--provider", "fake", "--receipt-file", str(receipt)]

    def invoke(*args, data=None, path=archive, **overrides):
        return subprocess.run([sys.executable, "-B", "-c", DRIVER, str(CLI), str(path),
                               *args, *flags], input=data, capture_output=True,
                              cwd=ROOT / "tools", env={**env, **overrides}, timeout=15)

    decide = ["decide", "Choose", "--options", "A,B", "--why"]
    for opt in ({"AMP_HISTORY": "0"}, {"AMP_TELEMETRY": "0"}):
        assert invoke(*decide, **opt).returncode == 0
    disabled = subprocess.run([sys.executable, "-B", "-c", DRIVER, str(CLI), str(archive),
                               *decide, "--provider", "fake", "--no-telemetry"],
                              cwd=ROOT / "tools", env=env, capture_output=True, timeout=15)
    assert disabled.returncode == 0
    assert not archive.exists()
    result = invoke(*decide)
    expected = subprocess.run([str(CLI), *decide, *flags], env=env, capture_output=True, check=True)
    assert result.stdout == expected.stdout and not result.stderr
    db = connect(archive)
    request, response = db.execute("SELECT request,response FROM consultations").fetchone()
    packet = json.loads(request)
    assert packet["goal"] == "Choose" and json.loads(response)["contribution"]["option_id"] == "A"
    save(db, json.loads(response)["receipt"], "duplicate")
    db.commit()
    assert db.execute("SELECT count(*) FROM consultations").fetchone()[0] == 1
    packet["goal"] = "Select a label"
    data = json.dumps(packet).encode()
    file = root / "request.json"
    file.write_bytes(data)
    for source in ("-", str(file)):
        result = invoke("run", "--request", source, data=data if source == "-" else None)
        assert result.returncode == 0 and not result.stderr, result.stderr
        key = json.loads(result.stdout)["receipt_id"]
        assert db.execute("SELECT question FROM history WHERE receipt_id=?", (key,)).fetchone() == (packet["goal"],)
    before = len(receipt.read_bytes().splitlines())
    failed = invoke(*decide, path=root / "absent" / "db")
    assert failed.stdout == expected.stdout and failed.returncode == 0
    assert b"history unavailable" in failed.stderr
    assert len(receipt.read_bytes().splitlines()) == before + 1
    failed = invoke(*decide, "--fixture", "failed", "--json")
    assert failed.returncode == 5 and json.loads(failed.stdout)["status"] == "failed"
    assert db.execute("SELECT count(*) FROM history WHERE outcome='failed' AND answer IS NULL").fetchone()[0] == 1
    assert "sk-" not in encode({"goal": "sk-" + "x"*30})
    db.close()
print("Consultation history checks passed")
