"""One isolated amp installation covers every guide. No credentials or network required."""
import json
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'skills/amp/scripts'))
import consult
binary = Path(os.environ.get("AMP_BIN") or os.environ.get("BABYASTRA_BIN", root / "target/debug/amp")).resolve()
if os.name == "nt":
    binary = binary.with_suffix(".exe")
env = {k: v for k, v in os.environ.items() if not k.startswith("BABY_ASTRA_")}
pilot = root / "docs/research/2026-12-19-initial-pilot/fixtures"
ask = {"schema_version": 1, "operation": "ask", "goal": "What is visible?", "payload": {}}


def invoke(cwd, req, *files, command="validate", provider=None, expect=0):
    args = [binary, command, "--request", "-"]
    for f in files:
        args.extend(["--attach", f])
    if provider:
        args.extend(["--provider", provider])
    result = subprocess.run(args, input=json.dumps(req).encode(), cwd=cwd,
                            capture_output=True, timeout=20, env={**env, "CODEX_HOME": str(cwd / "empty")})
    assert result.returncode == expect, (result.returncode, result.stdout, result.stderr)
    assert b"PRIVATE_CANARY" not in result.stdout + result.stderr
    return json.loads(result.stdout)


with tempfile.TemporaryDirectory() as temp:
    cwd = Path(temp)
    folder = shutil.copytree(root / "skills/amp", cwd / "amp")
    assert set((root / "skills").rglob("SKILL.md")) == {
        root / "skills/amp/SKILL.md", root / "skills/amp-swarm/SKILL.md"}
    assert "$amp-swarm" in (root / "skills/amp/SKILL.md").read_text(encoding="utf8")
    assert "## Scaffold a team" in (root / "skills/amp-swarm/SKILL.md").read_text(encoding="utf8")
    entry = folder / "SKILL.md"
    main = entry.read_text(encoding="utf8")
    index = main.split("## Adaptive execution", 1)[1].split("## AMP Swarm", 1)[0]
    modules = re.findall(r"\]\(([a-z]+\.md)\)", index)
    assert modules == ["delegation.md", "workspace.md", "continuity.md", "stalls.md",
                       "creative.md", "completion.md", "request.md"]
    assert "## Blocking recovery gate" in main and "## Consultation budget" in main
    main += "\n".join((folder / module).read_text(encoding="utf8") for module in modules)
    assert main.startswith('---\nname: amp\ndescription: "amp')
    # Check the bundled guidance separately from the solver study.
    intent = main.split("## Understand the user's real objective", 1)[1].split("## Before the first", 1)[0]
    assert "literal answer" in intent and "unless superseded" in intent
    assert "cost per success" in intent and "same units and denominator" in intent
    assert "workflow guidance separate from evidence" in intent
    taste = main.split("## Follow Astra's creative judgment", 1)[1].split("\n## ", 1)[0]
    assert "use Astra's option for the delivered result" in taste
    assert "Luna's own preference" in taste and "not a valid reason" in taste
    assert "scripts/taste_gate.py" in taste and "Exit 0 is required" in taste
    assert "SHA-256" in taste and "verifies response and artifact bytes" in taste
    assert "structured JSON response from Astra's `amp run`" in taste
    assert "Audience preference is reported separately" in taste
    assert "does not override Astra's choice" in taste
    taste_gate = folder / "scripts/taste_gate.py"
    assert taste_gate.is_file()
    decision = {
        "schema_version": 1,
        "options": ["astra", "luna"],
        "astra_choice": "astra",
        "luna_initial_choice": "luna",
        "final_choice": "astra",
        "astra_evidence": {"path": "astra-response.json", "sha256": ""},
        "artifact": {"path": "render.txt", "sha256": hashlib.sha256(b"candidate").hexdigest(), "choice": "astra"},
    }
    record = cwd / "taste-decision.json"
    (cwd / "render.txt").write_bytes(b"candidate")
    response = {
        "schema_version": 1,
        "receipt_id": "0123456789abcdef0123456789abcdef",
        "operation": "decide",
        "status": "completed",
        "contribution": {"type": "selection", "option_id": "astra"},
        "receipt": {"receipt_id": "0123456789abcdef0123456789abcdef", "outcome": "completed",
                    "dispatch_count": 1, "synthetic": False, "served_model": "gpt-6.3-astra"},
    }
    (cwd / "astra-response.json").write_text(json.dumps(response), encoding="utf8")
    decision["astra_evidence"]["sha256"] = hashlib.sha256((cwd / "astra-response.json").read_bytes()).hexdigest()
    record.write_text(json.dumps(decision), encoding="utf8")
    checked = subprocess.run([sys.executable, taste_gate, record], cwd=cwd, capture_output=True, text=True)
    assert checked.returncode == 0 and '"status": "pass"' in checked.stdout
    decision["final_choice"] = "luna"
    decision["artifact"]["choice"] = "luna"
    record.write_text(json.dumps(decision), encoding="utf8")
    checked = subprocess.run([sys.executable, taste_gate, record], cwd=cwd, capture_output=True, text=True)
    assert checked.returncode == 1 and '"status": "fail"' in checked.stdout
    decision["artifact"]["choice"] = "luna"
    decision["override"] = {
        "reason": "audience_conflict",
        "evidence": ["pilot-42"],
        "review": {"status": "approved", "reviewer": "reviewer-2"},
    }
    record.write_text(json.dumps(decision), encoding="utf8")
    checked = subprocess.run([sys.executable, taste_gate, record], cwd=cwd, capture_output=True, text=True)
    assert checked.returncode == 1 and '"reason": "audience_evidence_does_not_override_astra"' in checked.stdout
    checked = subprocess.run([sys.executable, taste_gate, record, "--allow-audience-override"], cwd=cwd, capture_output=True, text=True)
    assert checked.returncode == 2
    # Confirm that the gate consumes the actual response-v1 shape and refuses a fake dispatch.
    request = {"schema_version": 1, "operation": "decide", "goal": "Pick one option.",
               "payload": {"options": [{"id": "astra", "text": "Astra option"},
                                          {"id": "luna", "text": "Luna option"}], "why": True}}
    result = subprocess.run([binary, "run", "--provider", "fake", "--json", "--request", "-"],
                            input=json.dumps(request).encode(), cwd=cwd, capture_output=True, timeout=20, env=env)
    assert result.returncode == 0, (result.stdout, result.stderr)
    fake_response = json.loads(result.stdout)
    assert fake_response["status"] == "completed" and fake_response["receipt"]["synthetic"] is True
    fake_path = cwd / "fake-response.json"
    fake_path.write_bytes(result.stdout)
    fake_choice = fake_response["contribution"]["option_id"]
    fake_decision = {**decision, "astra_choice": fake_choice, "luna_initial_choice": fake_choice,
                     "final_choice": fake_choice, "override": None}
    fake_decision["artifact"] = {"path": "render.txt", "sha256": hashlib.sha256(b"candidate").hexdigest(),
                                 "choice": fake_choice}
    fake_decision["astra_evidence"] = {"path": fake_path.name,
                                       "sha256": hashlib.sha256(result.stdout).hexdigest()}
    record.write_text(json.dumps(fake_decision), encoding="utf8")
    checked = subprocess.run([sys.executable, taste_gate, record], cwd=cwd, capture_output=True, text=True)
    assert checked.returncode == 2 and '"status": "invalid"' in checked.stdout
    assert "astra_receipt_not_live_single_completion" in checked.stdout
    assert "before classifying the task as complete" in main
    delivery = main.split("## Deliver", 1)[1].split("## Request shape", 1)[0]
    assert "Before ending a turn, execute the next authorized step" in delivery
    assert "If an unmet criterion has a known, permitted next action" in delivery
    assert delivery.index("Apply explicit scope first") < delivery.index("Before ending a turn, execute")
    assert "Do not wait for AMP Watch" in delivery and "Honor explicit stops, pauses" in delivery
    assert "Reconcile updates in order" in delivery and "most consequential omission" in delivery
    for prompt in ("Intent", "Creative direction", "Final delivery"):
        assert f"**{prompt}**" in main
    assert "cite it and stop" not in (folder / "references/product.md").read_text(encoding="utf8")
    # Exercise the published first-match policy offline. No inference or model scoring.
    policy = main.split("| Condition | Action |", 1)[1].split("## Execute", 1)[0]
    rows = re.findall(r"^\| ([^|]+?) \| ([^|]+?) \|$", policy, re.M)
    cases = [
        ({"Paused or complete", "Unresolved user preference"}, "Stop"),
        ({"Unresolved user preference", "Available and material"}, "Ask the user"),
        ({"Unresolved user preference", "Spent or unknown"}, "Ask the user"),
        ({"Unresolved user preference", "Required final judgment ready"}, "Ask the user"),
        ({"Unresolved user preference", "Explicit authorized consultation"}, "Ask the user"),
        ({"Paused or complete", "Available and material"}, "Stop"),
        ({"Settled by evidence", "Available and material"}, "Execute locally"),
        ({"Missing input or permission", "Available and material"}, "Gather authorized evidence locally"),
        ({"Spent or unknown", "Explicit authorized consultation", "Available and material"}, "Diagnose locally"),
        ({"Known deciding check", "Available and material"}, "Run it and reassess"),
        ({"Required final judgment pending", "Available and material"}, "Consult once"),
        ({"Required final judgment pending", "Explicit authorized consultation"}, "Consult once"),
        ({"No material choice"}, "Execute locally"),
        ({"Explicit authorized consultation", "Settled by evidence"}, "Consult once"),
        ({"Missing input or permission", "Explicit authorized consultation"}, "Gather authorized evidence locally"),
        ({"Paused or complete", "Explicit authorized consultation"}, "Stop"),
        ({"Paused or complete", "Missing input or permission"}, "Stop"),
        ({"Required final judgment ready", "Settled by evidence"}, "Consult once"),
        ({"Spent or unknown", "Required final judgment ready"}, "Diagnose locally"),
        ({"Missing input or permission", "Required final judgment ready"}, "Gather authorized evidence locally"),
        ({"Available and material"}, "Consult once"),
    ]
    def decision(conditions):
        return next(action for condition, action in rows if condition in conditions)

    for conditions, expected in cases:
        assert decision(conditions) == expected
    assert "request_user_input_async" in intent and "checkboxes" in intent
    assert "which interpretation best explains" not in main
    # Replay the guide's paired examples through the same first-match table.
    examples = dict(re.findall(r"^\| Shorter \| ([^|]+) \| ([^|]+) \|", intent, re.M))
    for context, expected in (
        ("Clip and caption both in play", "Ask the user"),
        ("Only the caption is in play", "Execute locally"),
    ):
        assert decision({examples[context], "Available and material"}) == expected
    assert all(flag in main for flag in ("--review", "--model", "--once", "--review-sha256", "--journal"))
    assert "single_suite" in (folder / "references/engineering.md").read_text(encoding="utf8")
    assert "If permission is missing, pause" not in (folder / "references/RECOVERY.md").read_text(encoding="utf8")
    for rule in ("Compare consequence of error first", "earliest decision",
                 "unknown in the handoff", "Mark spent on dispatch or uncertain dispatch",
                 "reject conflicting or unauthorized actions", "regression of a prior pass",
                 "retest changed outputs and their dependents", "saved baseline"):
        assert rule in main, rule
    judgments = main.split("| Unresolved judgment", 1)[1].split("## Consultation budget", 1)[0]
    assert set(re.findall(r"^\| (\w+) \|", judgments, re.M)) == {
        "Goal", "Decomposition", "Method", "Product", "Architecture", "Verification",
        "Diagnosis", "Recovery", "Media", "Teaching", "Delivery",
    }
    for doc in ("README.md", "README.zh-CN.md", "skills/README.md"):
        title = "# amp" if doc.startswith("skills/") else '<h1 align="center">amp</h1>'
        assert title in (root / doc).read_text(encoding="utf8").splitlines()
    guides = set((folder / "references").rglob("*.md"))
    assert {p.stem for p in guides} >= {"engineering", "product", "RECOVERY", "teach", "visual", "audio", "video"}
    assert {folder / link for link in re.findall(r"\]\((references/[^)]+)\)", main)} == guides
    for path in [entry, *sorted(guides)]:
        body = main if path == entry else path.read_text(encoding="utf8")
        for link in re.findall(r"\]\(([^)]+)\)", body):
            if re.fullmatch(r'codex://threads/[A-Za-z0-9_-]+', link):
                continue
            target = (path.parent / link).resolve()
            assert target.is_relative_to(folder.resolve()) and target.is_file(), target
        if path == folder / "references/watch.md":
            assert "## Setup and changes" in body and "## Self-contained heartbeat" in body
            assert body.count("{{COORDINATOR}}") == 2 and body.count("{{ROSTER}}") == 2
            assert len(re.findall(r"```text\n.*?\n```", body, re.S)) == 1
            continue
        if path in guides:
            assert "Consult when " in body and "Skip advice " in body
        if path.stem == "video":
            assert (folder / "scripts/grid.py").is_file()
            continue
        example, = re.findall(r"\x60{3}json\n(.*?)\n\x60{3}", body, re.S)
        request = json.loads(example)
        if path == entry:
            assert request["operation"] == "ask" and request["payload"] == {}
            main_packet = request
        if request["operation"] == "ask":
            assert not consult.context_issues(request), (path, consult.context_issues(request))
            review_env = {k: v for k, v in env.items()
                          if not k.startswith(("AMP_", "OPENAI_", "OPENROUTER_"))}
            review_env.update(HOME=str(cwd), USERPROFILE=str(cwd), CODEX_HOME=str(cwd / "empty"))
            for tier in ("routine", "strong"):
                result = subprocess.run([binary, "validate", "--review", "--tier", tier, "--request", "-"],
                                        input=json.dumps(request).encode(), cwd=cwd, env=review_env,
                                        capture_output=True, timeout=20)
                assert result.returncode == 0, (path, tier, result.stdout, result.stderr)
                review = json.loads(result.stdout)
                assert review["valid"] and re.fullmatch(r"[0-9a-f]{64}", review["review_sha256"]), (path, tier)
        assert invoke(cwd, request)["valid"]
        r = invoke(cwd, request, command="run", provider="fake")
        assert r["receipt"]["dispatch_count"] == 1 and r["receipt"]["synthetic"]

    # Reproduce the transition from an inconclusive local check to an
    # authorized consultation and resume. Only the fake provider is reachable.
    packet = json.loads(re.search(r"`{3}json\n(.*?)\n`{3}",
                                 (folder / "references/engineering.md").read_text(encoding="utf8"), re.S)[1])
    trace = []
    spent = False
    for conditions in ({"Known deciding check"}, set(), {"Explicit authorized consultation"}):
        conditions.add("Available and material")
        if spent:
            conditions.add("Spent or unknown")
        action = decision(conditions)
        trace.append(action)
        if action == "Consult once":
            assert invoke(cwd, packet)["valid"]
            spent = True
            receipt = invoke(cwd, packet, command="run", provider="fake")["receipt"]
            assert receipt["synthetic"] and receipt["dispatch_count"] == 1
    assert trace == ["Run it and reassess", "Consult once", "Diagnose locally"]

with tempfile.TemporaryDirectory() as temp:
    cwd = Path(temp)
    code = cwd / "PRIVATE_CANARY.py"
    code.write_text("print('PRIVATE_CANARY')\n", encoding="utf8")
    png, wav = pilot / "visual/cue.png", pilot / "audio/fixture3.wav"
    cue = dict(ask, goal="Does the tutorial cue align with the visual change?",
               evidence=["Frame and audio timestamps share the same source origin."],
               constraints=["Report uncertainty and propose a regression check."])
    pair = invoke(cwd, cue, png, wav)["attachments"]
    assert [a["kind"] for a in pair] == ["image", "audio"]
    result = invoke(cwd, cue, png, wav, command="run", provider="fake")
    receipt = result["receipt"]
    assert receipt["synthetic"] and receipt["dispatch_count"] == 1
    assert receipt["attachments"] == pair
    files = (png, wav, code, root / "assets/baby-astra.jpg")
    info = invoke(cwd, ask, *files)["attachments"]
    assert [a["kind"] for a in info] == ["image", "audio", "text", "image"]
    assert info[1]["frames"] == 48000 and info[3]["width"] == 1280
    r = invoke(cwd, ask, *files, command="run", provider="fake")
    assert r["receipt"]["attachments"] == info and r["receipt"]["dispatch_count"] == 1
    assert "4 attachments" in r["contribution"]["text"]
    no_login = invoke(cwd, main_packet, code, command="run", provider="codex", expect=4)
    assert no_login["receipt"]["dispatch_count"] == 0
    assert no_login["code"] in ("codex_feature_disabled", "codex_login_required")
    for name, data in [("empty.txt", b""), ("binary.rs", b"\0x"), ("invalid.py", b"\xff"),
                       ("bad.wav", b"RIFF"), ("fake.jpg", png.read_bytes()),
                       ("auth.json", b"{}"), ("large.md", b"x"*65537),
                       ("bad.png", b"\x89PNG\r\n\x1a\nbad"), ("test.mp4", b"abc")]:
        bad = cwd / name
        bad.write_bytes(data)
        assert invoke(cwd, ask, bad, command="run", provider="fake", expect=4)["receipt"]["dispatch_count"] == 0
    for batch in [(cwd,), ("https://example.invalid/x.png",), (pilot / "audio/fixture30.wav",),
                  (pilot / "audio/fixture15.wav", wav), files + (png,)]:
        invoke(cwd, ask, *batch, expect=4)
    invoke(cwd, dict(ask, attachments=[str(code)]), expect=4)
print("Two skill entrypoints, seven packets, offline attachments and fail-closed checks passed.")

# The local execution gate must fail closed before launching broad commands.
with tempfile.TemporaryDirectory() as temp:
    cwd = Path(temp)
    gate = shutil.copytree(root / "skills/amp", cwd / "amp") / "scripts/recovery_gate.py"
    gate_env = dict(env, PATH=str(binary.parent) + os.pathsep + env["PATH"])
    for command in ([binary, "guard", "--request", "-"], [sys.executable, gate]):
        sentinel = cwd / "broad-ran"
        broad = [sys.executable, "-c", "from pathlib import Path; Path('broad-ran').touch()"]
        for prerequisite, timeout, expected in (
            ([sys.executable, "-c", "raise SystemExit(17)"], "10", 17),
            ([sys.executable, "-c", "import time; time.sleep(3)"], "0.1", 124),
            ([str(cwd / "missing-executable")], "10", 126),
            ([], "10", 2),
            (broad, "10", 2),
        ):
            result = subprocess.run([*command, "--timeout", timeout],
                                    input=json.dumps({"preflight": prerequisite, "broad": broad}).encode(),
                                    cwd=cwd, env=gate_env, capture_output=True, timeout=15)
            assert result.returncode == expected, (result.returncode, result.stderr)
            assert not sentinel.exists()
        result = subprocess.run(command,
                                input=json.dumps({"preflight": [sys.executable, "-c", "print('identity')"],
                                                  "broad": broad}).encode(),
                                cwd=cwd, env=gate_env, capture_output=True, timeout=15)
        assert result.returncode == 0 and sentinel.exists()
        assert b"identity" in result.stdout
        result = subprocess.run(command,
                                input=json.dumps({"preflight": [sys.executable, "-c", "pass"],
                                                  "broad": [sys.executable, "-c", "raise SystemExit(23)"]}).encode(),
                                cwd=cwd, env=gate_env, capture_output=True, timeout=15)
        assert result.returncode == 23
        sentinel.unlink()
print("Recovery gate blocked failure, timeout, launch error and malformed input; preserved broad status.")

# Synthetic host-side reply correlation for the documented fallback. The CLI
# cannot read the host; these checks do not establish a real delivery.
def reply_matches(message, reply, used_turns):
    identity = (message["host"], message["thread"], message["send_turn"])
    if (not all(identity) or identity in used_turns or not reply.get("reply_turn")
            or reply["reply_turn"] == message["send_turn"]):
        return False
    if any(reply.get(k) != message[k] for k in ("host", "thread", "recipient", "id", "send_turn")):
        return False
    body = message["body"]
    digest = hashlib.sha256(body.encode("utf8")).hexdigest()
    if "body" not in reply and "sha256" not in reply:
        return False
    return (("body" not in reply or reply["body"] == body)
            and ("sha256" not in reply or reply["sha256"] == digest))


message = dict(host="codex", thread="qa-thread", recipient="qa", id="review-1",
               send_turn="send-1", body="Check retry patch v2")
# The inbound prompt is unavailable. Only the observed recipient reply is supplied.
reply = dict(host="codex", thread="qa-thread", recipient="qa", id="review-1",
             send_turn="send-1", reply_turn="reply-1",
             sha256=hashlib.sha256(message["body"].encode("utf8")).hexdigest())
assert reply_matches(message, reply, set())
assert reply_matches(message, dict(reply, body=message["body"]), set())
for field, wrong in [("id", "review-2"), ("thread", "other"), ("host", "other"),
                     ("recipient", "other"), ("send_turn", "other"), ("reply_turn", "")]:
    assert not reply_matches(message, dict(reply, **{field: wrong}), set())
assert not reply_matches(message, dict(reply, body="Wrong patch"), set())
assert not reply_matches(message, dict(reply, sha256="wrong"), set())
assert not reply_matches(message, dict(reply, reply_turn="send-1"), set())
assert not reply_matches(message, {k: v for k, v in reply.items() if k != "sha256"}, set())
assert not reply_matches(message, reply, {("codex", "qa-thread", "send-1")})

# A successful command can leave the task unchanged. A focused preflight
# checks current manager verification before permitting a first route.
# The guard itself only enforces exit status and order.
with tempfile.TemporaryDirectory() as temp:
    cwd = Path(temp)
    state = cwd / "task.json"
    sentinel = cwd / "action-ran"
    preflight = [sys.executable, "-c",
                 "import json,sys; s=json.load(open('task.json')); "
                 "sys.exit(0 if s['revision']==2 and s['verified_revision']==2 and s['authorized'] and "
                 "s['delivery']=='not-sent' else 1)"]
    action = [sys.executable, "-c", "from pathlib import Path; Path('action-ran').touch()"]
    plan = json.dumps(dict(preflight=preflight, broad=action)).encode()
    stale = dict(revision=1, verified_revision=1, authorized=True, delivery="not-sent")
    state.write_text(json.dumps(stale), encoding="utf8")
    for _ in range(2):
        noop = subprocess.run([sys.executable, "-c", "pass"], cwd=cwd, env=env, timeout=10)
        assert noop.returncode == 0
        assert json.loads(state.read_text(encoding="utf8")) == stale
        result = subprocess.run([binary, "guard", "--request", "-"], input=plan,
                                cwd=cwd, env=env, capture_output=True, timeout=10)
        assert result.returncode != 0 and not sentinel.exists()
        assert json.loads(state.read_text(encoding="utf8")) == stale
    for delivery, authorized, verified in [("uncertain", True, 2), ("sent", True, 2),
                                           ("not-sent", False, 2), ("not-sent", True, 1)]:
        state.write_text(json.dumps(dict(revision=2, verified_revision=verified,
                                         authorized=authorized, delivery=delivery)), encoding="utf8")
        result = subprocess.run([binary, "guard", "--request", "-"], input=plan,
                                cwd=cwd, env=env, capture_output=True, timeout=10)
        assert result.returncode != 0 and not sentinel.exists()
    state.write_text(json.dumps(dict(revision=2, verified_revision=2, authorized=True,
                                     delivery="not-sent")), encoding="utf8")
    result = subprocess.run([binary, "guard", "--request", "-"], input=plan,
                            cwd=cwd, env=env, capture_output=True, timeout=10)
    assert result.returncode == 0 and sentinel.exists()


def verify(kind, packet, expected, reason):
    result = subprocess.run([binary, "verify", kind, "--request", "-"],
                            input=json.dumps(packet).encode(), capture_output=True, env=env, timeout=10)
    assert result.returncode == expected, (result.stdout, result.stderr)
    data = json.loads(result.stdout)
    assert data["status"] == ["verified", "failed", "invalid"][expected] and data["reason"] == reason, data
    return data


with tempfile.TemporaryDirectory() as temp:
    import hashlib
    game = Path(temp) / "game"
    launcher = Path(temp) / "launcher"
    game.write_bytes(b"abc")
    launcher.write_bytes(b"abc")
    packet = dict(expected_path=str(game), observed_path=str(game),
                  expected_sha256=hashlib.sha256(b"abc").hexdigest())
    verify("artifact", packet, 0, "path_and_digest_match")
    verify("artifact", dict(packet, observed_path=str(launcher)), 1, "path_mismatch")
    verify("artifact", dict(packet, expected_sha256="xyz"), 2, "invalid_expectation")
    # A file mismatch must stop broad QA even when both files have identical bytes.
    request = Path(temp) / "identity.json"
    plan = dict(preflight=[str(binary), "verify", "artifact", "--request", str(request)],
                broad=[str(binary), "--version"])
    for observed, code in [(launcher, 1), (game, 0)]:
        request.write_text(json.dumps(dict(packet, observed_path=str(observed))), encoding="utf8")
        result = subprocess.run([binary, "guard", "--request", "-"], cwd=temp, env=env,
                                input=json.dumps(plan).encode(), capture_output=True, timeout=10)
        assert result.returncode == code and (b"amp " in result.stdout) == (code == 0)
    game.write_bytes(b"changed")
    verify("artifact", packet, 1, "digest_mismatch")
    game.unlink()
    verify("artifact", packet, 1, "path_unavailable")

for runner, output in [
    ("cargo", "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s"),
    ("unittest", "Ran 1 test in 0.001s\n\nOK"),
]:
    packet = dict(runner=runner, exit_code=0, output=output)
    assert verify("tests", packet, 0, "tests_passed")["passed"] == 1
    verify("tests", dict(packet, exit_code=1), 1, "runner_failed")
    verify("tests", dict(packet, output="OK"), 1, "invalid_or_failed_summary")
    empty = output.replace("1 passed", "0 passed").replace("1 test in", "0 tests in")
    verify("tests", dict(packet, output=empty), 1, "no_tests_executed")
print("Native artifact and test checks passed.")
subprocess.run([sys.executable, "-I", "-B", str(root / "tests/consult.py")],
               env=dict(env, AMP_BIN=str(binary)), check=True)
subprocess.run([sys.executable, "-I", "-B", str(root / "tests/auto_amp.py")], check=True)

# Exercise the real checkpoint protocol without touching the user's notes.
with tempfile.TemporaryDirectory() as temp:
    home = Path(temp)
    checkpoint_env = dict(env, HOME=temp, USERPROFILE=temp,
                          PATH=str(binary.parent) + os.pathsep + env.get("PATH", ""))
    workspace = root / "skills/amp/scripts/workspace.py"

    def checkpoint(*args):
        return subprocess.run([sys.executable, "-B", str(workspace), "checkpoint-test", *args],
                              cwd=home, env=checkpoint_env, capture_output=True, timeout=20)

    assert checkpoint().returncode == 0
    scratch = next((home / ".amp/private-notes").rglob("SCRATCH.md"))
    # This fixture exercises legacy outcome selection independently of the
    # decision protocol, which has its own checkpoint integration tests.
    ledger = scratch.with_name("checkpoints.jsonl")
    assert "<!-- amp-checkpoints: checkpoint-test -->" in scratch.read_text(encoding="utf8")
    assert ledger.is_file()
    ledger.unlink()
    scratch.write_text("## Outcomes\n- [ ] Export\n", encoding="utf8")
    candidates = scratch.with_name("candidates.json")
    candidate = dict(benefit=1, effort=1, basis="one row", check="inspect export")
    candidates.write_text(json.dumps({"Export": candidate}), encoding="utf8")
    result = checkpoint("--checkpoint")
    assert result.returncode == 1 and json.loads(result.stdout)["priority"]["next"] == "Export"
    assert b"CONTINUE - Execute the next authorized action now" in result.stderr
    candidates.write_text(json.dumps({"Export": dict(candidate, blocked=True)}), encoding="utf8")
    result = checkpoint("--checkpoint")
    assert result.returncode == 1 and json.loads(result.stdout)["priority"]["next"] is None
    assert b"CONTINUE" not in result.stderr
    scratch.write_text("## Outcomes\n- [ ] Export\n- [ ] Archive\n", encoding="utf8")
    candidates.write_text(json.dumps({"Export": candidate, "Archive": dict(candidate, blocked=True)}),
                          encoding="utf8")
    result = checkpoint("--checkpoint")
    assert result.returncode == 1 and json.loads(result.stdout)["priority"]["next"] == "Export"
    assert b"CONTINUE" in result.stderr
    candidates.write_text(json.dumps({"Export": dict(candidate, effort=21)}), encoding="utf8")
    result = checkpoint("--checkpoint")
    assert result.returncode == 1 and json.loads(result.stdout)["priority"]["split"] == "Export"
    assert b"CONTINUE" not in result.stderr
    artifact = home / "export.txt"
    artifact.write_bytes(b"export")
    scratch.write_text("## Outcomes\n- [x] Export | inspected\n", encoding="utf8")
    evidence = dict(inspected="export", observed="matches", why="all rows present",
                    files={str(artifact): hashlib.sha256(b"export").hexdigest()})
    scratch.with_name("evidence.json").write_text(json.dumps({"Export": evidence}), encoding="utf8")
    result = checkpoint("--checkpoint")
    assert result.returncode == 0 and json.loads(result.stdout)["status"] == "verified"
    assert b"CONTINUE" not in result.stderr
    artifact.write_bytes(b"changed")
    candidates.write_text(json.dumps({"Export": candidate}), encoding="utf8")
    result = checkpoint("--checkpoint")
    assert result.returncode == 1 and json.loads(result.stdout)["reopen"]["Export"] == "digest_mismatch"
    assert json.loads(result.stdout)["priority"]["next"] == "Export" and b"CONTINUE" in result.stderr
