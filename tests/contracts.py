"""Offline black-box v1 tests. Pass --schemas for independent Draft 2020-12 checks."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests/fixtures"
BIN = Path(os.environ.get("AMP_BIN") or os.environ.get("BABYASTRA_BIN", ROOT / "target/debug/amp")).resolve()
if os.name == "nt":
    BIN = BIN.with_suffix(".exe")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("BABY_ASTRA_")}
SECRET = "CANARY_DO_NOT_LOG"
ENV["AMP_TELEMETRY"] = "0"
ENV.update(BABY_ASTRA_API_KEY=SECRET, BABY_ASTRA_BASE_URL="https://" + SECRET)
validators = {}
if "--schemas" in sys.argv:
    from jsonschema import Draft202012Validator
    for kind in ("request", "profile", "response", "receipt"):
        schema = json.loads((ROOT / f"schemas/{kind}-v1.json").read_bytes())
        Draft202012Validator.check_schema(schema)
        validators[kind] = Draft202012Validator(schema)


def check(kind, data):
    if validators:
        validators[kind].validate(data)


def invoke(*args, data=b"", exit=0, env=None, cwd=None):
    proc = subprocess.run([BIN, *args], input=data, capture_output=True,
                          env={**ENV, **(env or {})}, cwd=cwd, timeout=20)
    assert SECRET.encode() not in proc.stdout + proc.stderr
    assert proc.returncode == exit, (args, proc)
    return json.loads(proc.stdout)


def run(data, *args, exit=0, **kwargs):
    if isinstance(data, dict):
        data = json.dumps(data).encode()
    result = invoke("run", "--request", "-", "--provider", "fake", *args,
                    data=data, exit=exit, **kwargs)
    check("response", result)
    receipt = result["receipt"]
    check("receipt", receipt)
    assert result["schema_version"] == receipt["schema_version"] == 1
    assert result["request_id"] == result["receipt_id"] == receipt["receipt_id"]
    assert receipt["outcome"] == result["status"]
    assert receipt["operation"] == result["operation"]
    assert receipt["dispatch_count"] == (0 if exit == 4 else 1)
    assert result["receipt_write_failed"] == (exit == 8)
    for key in ("input_tokens", "output_tokens", "reasoning_tokens", "cached_tokens",
                "estimated_usd", "confirmed_usd", "subscription_units"):
        assert receipt[key] is None
    return result


def stable(obj):
    return {k: stable(v) for k, v in obj.items() if k not in
            ("request_id", "receipt_id", "elapsed_ms")} if isinstance(obj, dict) else obj


decision = json.loads((FIX / "decide.json").read_bytes())
check("request", decision)
for row in json.loads((FIX / "profiles.json").read_bytes()):
    args = ["--profile", row["profile"]]
    a = run(decision, *args)
    assert stable(a) == stable(run(decision, *args))
    assert a["contribution"]["option_id"] == row["answer"]
    receipt = a["receipt"]
    assert receipt["synthetic"] and receipt["provider"] == receipt["served_model"] == "fake"
    assert receipt["profile"]["name"] == row["profile"]
    assert receipt["profile"]["context"] == row["context"]
    check("profile", receipt["profile"])
    if validators:
        assert not validators["response"].is_valid(dict(a, operation="ask"))
        assert not validators["response"].is_valid(dict(a, status="insufficient"))
        assert not validators["receipt"].is_valid(dict(receipt, dispatch_count=2))

for op, fixture, exit_code, status, answer in json.loads((FIX / "cases.json").read_bytes()):
    req = dict(decision, operation=op, goal=SECRET,
               payload={"ask": {}, "improve": {"draft": SECRET},
                        "prompt": {"task": SECRET}}.get(op, decision["payload"]))
    check("request", req)
    obj = run(req, "--fixture", fixture, exit=exit_code)
    assert obj["status"] == status and obj.get("contribution") == answer
    if answer is None:
        assert "contribution" not in obj

raw = json.dumps(decision).encode()
for bad in [b"\xff", raw[:-2], b"[" * 33 + b"]" * 33, b" " * (2**20 + 1),
            b'{"goal":"duplicate",' + raw[1:], b'{"operation":"ask",' + raw[1:],
            raw.replace(b'"id": "A"', b'"id":"X","id":"A"'),
            raw.replace(b'"B"', b'"A"'), raw.replace(b'"B"', b'"INSUFFICIENT"'),
            raw.replace(b'"Beta"', b'"Alpha"'), dict(decision, schema_version=2),
            dict(decision, goal="  "), dict(decision, payload={"draft": "x"}),
            dict(decision, operation="ask", payload=[]),
            dict(decision, payload={"options": [["A","a"],["B","b"]]}),
            dict(decision, unknown=True), dict(decision, constraints=[""])]:
    run(bad, exit=4)
assert run(b" " * (2**20-len(raw)) + raw)["status"] == "completed"
for key, val in [("profile", "missing"), ("hard-tokens", "20"), ("context", "0"),
                 ("answer", "-1"), ("timeout-ms", "120001"), ("model", SECRET)]:
    run(raw, "--"+key, val, exit=4)
assert invoke("validate", "--request", "-", data=raw)["valid"]
ask = {"schema_version": 1, "operation": "ask", "goal": "Which deliverable should I complete?",
       "evidence": ["The request says ‘get it done’."], "constraints": ["Preserve unrelated work."],
       "payload": {}}
assert invoke("validate", "--request", "-", data=json.dumps(ask, ensure_ascii=False).encode("utf-8"))["valid"]
bad_ask = dict(ask, payload={"question": ask["goal"], "context": ask["evidence"][0]})
assert invoke("validate", "--request", "-", data=json.dumps(bad_ask).encode(), exit=4)["code"] == "invalid_json"
assert invoke("run", "--request", "-", data=raw, exit=4)["code"] == "explicit_fake_required"
cfg = ["config", "resolve", "--operation", "decide", "--profile", "compact-v1"]
env = {"BABY_ASTRA_CONTEXT": "70", "BABY_ASTRA_DECIDE_CONTEXT": "80"}
assert invoke(*cfg, env=env)["context"] == 80
assert invoke(*cfg, "--context", "90", env=env)["context"] == 90
with tempfile.TemporaryDirectory() as tmp:
    home = {"HOME": tmp, "USERPROFILE": tmp, "AMP_TELEMETRY": "1"}
    telemetry = Path(tmp) / ".amp" / "telemetry.jsonl"
    run(raw, "--no-telemetry", env=home)
    run(raw, "--receipt-file", str(Path(tmp) / "explicit.jsonl"), env=home)
    assert not telemetry.exists()
    first = run(raw, env=home)
    run(b"invalid", exit=4, env=home)
    rows = list(map(json.loads, telemetry.read_bytes().splitlines()))
    assert len(rows) == 2 and rows[0]["recorded_at_ms"] > 0
    assert rows[0]["receipt_id"] == first["receipt_id"]
    assert rows[1]["error_code"] == "invalid_json"
    assert SECRET.encode() not in telemetry.read_bytes()
    telemetry.write_bytes(b"broken")
    for command in [("run", "--request", "-"), ("decide", "Pick", "--options", "A,B", "--json")]:
        for fixture, expected in [("ok", 0), ("failed", 5)]:
            args = (*command, "--provider", "fake", "--fixture", fixture)
            baseline = invoke(*args, "--no-telemetry", data=raw, env=home, exit=expected)
            failed = invoke(*args, data=raw, env=home, exit=expected)
            assert failed["receipt_write_failed"] and telemetry.read_bytes() == b"broken"
            assert failed["receipt"]["dispatch_count"] == baseline["receipt"]["dispatch_count"] == 1
            for key in ("status", "code", "contribution"):
                assert failed.get(key) == baseline.get(key)
    path = Path(tmp)
    custom = path / "custom.toml"
    text = (ROOT / "profiles/default-v1.toml").read_text().replace("default-v1", "local-test")
    custom.write_text(text)
    assert invoke("config", "resolve", "--profile", custom)["name"] == "local-test"
    for bad in [text + "\nunknown=1", text + "\ncontext=123", text.replace("schema_version = 1", "schema_version = 2")]:
        custom.write_text(bad)
        run(raw, "--profile", custom, exit=4)
    before = run(raw, cwd=tmp)
    (path / "skills").mkdir()
    (path / "skills/SKILL.md").write_text(SECRET)
    assert stable(before) == stable(run(raw, cwd=tmp))
    assert run(raw, "--receipt-file", tmp, exit=8)["status"] == "completed"
    previous = custom.read_bytes()
    run(raw, "--receipt-file", custom, exit=8)
    assert custom.read_bytes() == previous
    log = path / "events.jsonl"
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        calls = list(pool.map(lambda _: run(raw, "--receipt-file", log), range(32)))
    lines = [json.loads(line) for line in log.read_bytes().splitlines()]
    assert len(lines) == len({r["receipt_id"] for r in lines}) == 32
    assert all(c["receipt"] in lines for c in calls)
    assert SECRET not in log.read_text() and tmp not in log.read_text()
print("v1 CLI contract suite passed", "with Draft 2020-12 validation" if validators else "")
