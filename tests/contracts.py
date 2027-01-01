"""Offline black-box v1 tests. Pass --schemas for independent Draft 2020-12 checks."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests/fixtures"
BIN = Path(os.environ.get("AMP_BIN") or ROOT / "target/debug/amp").resolve()
if os.name == "nt":
    BIN = BIN.with_suffix(".exe")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("BABY_ASTRA_")}
SECRET = "CANARY_DO_NOT_LOG"
ENV["AMP_TELEMETRY"] = "0"
ENV.update(BABY_ASTRA_API_KEY=SECRET, BABY_ASTRA_BASE_URL="https://" + SECRET)
validators = {}
if "--schemas" in sys.argv:
    from jsonschema import Draft202012Validator
    for kind in ("request", "response", "receipt"):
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
    with tempfile.TemporaryDirectory() as folder:
        digest = "invalid"
        if exit != 4 or "--fixture" in args:
            digest = invoke("validate","--provider","fake","--review","--request","-", data=data)["review_sha256"]
        result = invoke("run", "--request", "-", "--provider", "fake",
                        "--once", str(Path(folder)/"once"), "--review-sha256", digest, *args,
                        data=data, exit=exit, **kwargs)
    check("response", result)
    receipt = result["receipt"]
    check("receipt", receipt)
    assert result["schema_version"] == receipt["schema_version"] == 1
    assert result["receipt_id"] == receipt["receipt_id"]
    assert receipt["outcome"] == result["status"]
    assert receipt["operation"] == result["operation"]
    assert receipt["dispatch_count"] == (0 if exit == 4 else 1)
    assert "profile" not in receipt and "request_metrics" not in receipt
    return result


def stable(obj):
    return {k: stable(v) for k, v in obj.items() if k not in
            ("request_id", "receipt_id", "elapsed_ms")} if isinstance(obj, dict) else obj


decision = json.loads((FIX / "decide.json").read_bytes())
check("request", decision)
a = run(decision)
assert stable(a) == stable(run(decision))
receipt = a["receipt"]
assert receipt["synthetic"] and receipt["provider"] == receipt["served_model"] == "fake"
if validators:
    assert not validators["response"].is_valid(dict(a, operation="ask"))
    assert not validators["response"].is_valid(dict(a, status="insufficient"))
    assert not validators["receipt"].is_valid(dict(receipt, dispatch_count=2))

cases = json.loads((FIX / "cases.json").read_bytes())
assert cases
for op, fixture, exit_code, status, answer in cases:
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
print(f"Passed {len(cases)} outcome cases and request boundary checks.")
