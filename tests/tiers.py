"""Offline end-to-end check against a loopback Chat Completions stub."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

binary = Path(sys.argv[1]).resolve()
if os.name == "nt":
    binary = binary.with_suffix(".exe")
def context_preflight():
    goal = ("Objective: Preserve provider availability after upgrades\n"
            "Proposed approach: Reject builds that disable enabled providers\n"
            "Unresolved question: Which negative control detects silent loss?")
    good = dict(schema_version=1, operation="ask", goal=goal,
                evidence=["The installed build enables Codex"],
                constraints=["No network calls during installation"], payload={})
    with tempfile.TemporaryDirectory() as folder:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("BABY_ASTRA_", "AMP_", "OPENAI_", "OPENROUTER_"))}
        env.update(HOME=folder, USERPROFILE=folder, CODEX_HOME=folder, AMP_TELEMETRY="0")

        def invoke(packet, *args):
            p = subprocess.run([binary, *args], input=json.dumps(packet).encode(),
                               env=env, cwd=folder, capture_output=True, timeout=8)
            return p.returncode, json.loads(p.stdout)

        bad = [
            dict(good, goal="Which negative control detects silent loss?"),
            dict(good, evidence=[]),
            dict(good, constraints=[]),
            dict(good, evidence=["TODO"]),
            dict(good, constraints=["N/A"]),
            dict(good, evidence=[goal]),
            dict(good, evidence=["Which negative control detects silent loss?"]),
            dict(good, constraints=good["evidence"]),
            dict(good, goal=goal + "\nObjective: Duplicate label"),
        ]
        for tier, model in (("routine", "gpt-6-luna"), ("routine", "gpt-6.2-sol"),
                            ("strong", "gpt-6.3-astra")):
            env["AMP_" + tier.upper() + "_PROVIDER"] = "openai-api"
            env["AMP_" + tier.upper() + "_MODEL"] = model
            env["OPENAI_API_KEY"] = "offline-placeholder"
            for packet in bad:
                code, result = invoke(packet, "validate", "--review", "--request", "-", "--tier", tier)
                assert code == 4 and result["code"] == "insufficient_context", (tier, model, result)
                marker = Path(folder) / "native-intent"
                code, result = invoke(packet, "run", "--provider", "advisor", "--tier", tier,
                                      "--request", "-", "--once", str(marker))
                assert code == 4 and result["code"] == "insufficient_context", (tier, model, result)
                assert result["receipt"]["dispatch_count"] == 0 and not marker.exists()
            code, result = invoke(good, "validate", "--review", "--request", "-", "--tier", tier)
            assert code == 0 and "review_sha256" in result, result
        code, result = invoke(bad[1], "validate", "--request", "-")
        assert code == 0 and result["valid"], result
        for key in list(env):
            if key.startswith("AMP_") and key != "AMP_TELEMETRY" or key == "OPENAI_API_KEY":
                del env[key]
        for tier in ("routine", "strong"):
            for packet in bad:
                code, result = invoke(packet, "validate", "--review", "--request", "-", "--tier", tier)
                assert code == 4 and result["code"] == "insufficient_context", result
                marker = Path(folder) / "intent"
                code, result = invoke(packet, "run", "--provider", "advisor", "--tier", tier,
                                      "--request", "-", "--once", str(marker))
                assert code == 4 and result["code"] == "insufficient_context", result
                assert result["receipt"]["dispatch_count"] == 0 and not marker.exists()
            code, result = invoke(good, "validate", "--review", "--request", "-", "--tier", tier)
            assert code == 0 and "review_sha256" in result, result
        code, result = invoke(bad[1], "run", "--provider", "codex", "--model", "gpt-6.2-sol",
                              "--request", "-", "--once", str(Path(folder) / "intent"))
        assert code == 4 and result["code"] == "insufficient_context", result
        code, result = invoke(bad[1], "validate", "--review", "--request", "-", "--model", "gpt-6.2-sol")
        assert code == 4 and result["code"] == "insufficient_context", result
        code, result = invoke(bad[1], "validate", "--request", "-")
        assert code == 0 and result["valid"], result
        code, result = invoke(bad[1], "run", "--provider", "fake", "--request", "-")
        assert code == 0 and result["status"] == "completed", result
        unicode = dict(good, evidence=["La versión instalada incluye Codex"],
                       constraints=["保留所有历史记录"])
        code, result = invoke(unicode, "validate", "--review", "--request", "-", "--tier", "routine")
        assert code == 0, result


if len(sys.argv) > 2 and sys.argv[2] == "--context-only":
    context_preflight()
    print("Codex context preflight passed.")
    sys.exit(0)

# Optional build-only check. Pass comma-separated enabled Cargo features as the
# second argument (use 'none' for the default feature set).
if len(sys.argv) > 2:
    features = set(sys.argv[2].split(","))
    if "live" in features:
        features.update(("codex", "openai-api"))
    with tempfile.TemporaryDirectory() as folder:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("BABY_ASTRA_", "AMP_", "OPENAI_", "OPENROUTER_"))}
        env.update(HOME=folder, USERPROFILE=folder, CODEX_HOME=folder)
        settings = Path(folder) / ".env"
        for provider, feature in (("codex", "codex"), ("openai-api", "openai-api"), ("openrouter", "openrouter"),
                                  ("openai-compatible", "openrouter")):
            for tier in ("routine", "strong"):
                prefix = "AMP_" + tier.upper()
                config = f"{prefix}_PROVIDER={provider}\n"
                env.pop("OPENAI_API_KEY", None)
                if provider == "openai-api":
                    env["OPENAI_API_KEY"] = "private-test-key"
                elif provider != "codex":
                    config += f"{prefix}_MODEL=test-model\n{prefix}_API_KEY=private-test-key\n"
                if provider == "openai-compatible":
                    config += f"{prefix}_BASE_URL=http://127.0.0.1:1234/v1\n"
                settings.write_text(config, encoding="utf-8")
                p = subprocess.run([binary, "config", "resolve", "--tier", tier],
                                   env=env, cwd=folder, capture_output=True, timeout=8)
                assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
                result = json.loads(p.stdout)
                assert result["provider"] == provider
                assert result["provider_enabled"] is (feature in features), result
                assert b"private-test-key" not in p.stdout + p.stderr
        env["OPENAI_API_KEY"] = "private-test-key"
        for tier, model in (("routine", "gpt-6-luna"), ("routine", "gpt-6.2-sol"),
                            ("strong", "gpt-6.3-astra")):
            prefix = "AMP_" + tier.upper()
            settings.write_text(f"{prefix}_PROVIDER=openai-api\n{prefix}_MODEL={model}\n", encoding="utf-8")
            p = subprocess.run([binary, "config", "resolve", "--tier", tier], env=env,
                               cwd=folder, capture_output=True, timeout=8)
            assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
            result = json.loads(p.stdout)
            assert result["provider"] == "openai-api" and result["model"] == model, result
            assert result["provider_enabled"] is ("openai-api" in features), result
            assert b"private-test-key" not in p.stdout + p.stderr
    print("Configured provider build capabilities passed.")
    sys.exit(0)


packet = json.dumps(dict(schema_version=1, operation="ask", payload={},
    goal="Objective: Verify tier routing.\nProposed approach: Compare loopback results.\nUnresolved question: Does each tier use its configured model?",
    evidence=["The loopback server returns the requested model."],
    constraints=["No external network requests."])).encode()
requests = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        requests.append((self.path, self.headers.get("Authorization"), body))
        if len(requests) == 4:
            self.send_error(429)
            return
        reply = 'OK' if len(requests) < 3 else json.dumps(dict(choice="allow", constraints=["stage"]))
        data = json.dumps(dict(model=body["model"], choices=[
            dict(finish_reason="stop", message=dict(content=reply))])).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


with tempfile.TemporaryDirectory() as folder, HTTPServer(("127.0.0.1", 0), Handler) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BABY_ASTRA_", "AMP_", "OPENAI_", "OPENROUTER_"))}
    env.update(HOME=folder, USERPROFILE=folder, CODEX_HOME=folder, AMP_TELEMETRY="0")
    settings = Path(folder) / ".env"

    def cli(*args, code=0):
        p = subprocess.run([binary, *args], input=packet, env=env, cwd=folder,
                           capture_output=True, timeout=8)
        assert b"private-test-key" not in p.stdout + p.stderr
        assert p.returncode == code, (p.returncode, p.stdout, p.stderr)
        return json.loads(p.stdout)

    def resolve(tier):
        result = cli("config", "resolve", "--tier", tier)
        assert isinstance(result["provider_enabled"], bool)
        return result["provider"], result["model"], result["effort"]

    settings.write_text("AMP_ROUTINE_PROVIDER=\nAMP_STRONG_MODEL=\n")
    assert resolve("routine") == ("codex", "gpt-6.2-sol", "medium")
    assert resolve("strong") == ("codex", "gpt-6.3-astra", "medium")
    settings.write_text("AMP_ROUTINE_PROVIDER=openrouter\nAMP_ROUTINE_MODEL=minimax/minimax-m4\n")
    assert cli("config", "resolve", "--tier", "routine", code=4)["code"] == "external_api_key_required"
    both = """AMP_ROUTINE_PROVIDER=openrouter
AMP_ROUTINE_MODEL=minimax/minimax-m4
AMP_ROUTINE_EFFORT=medium
AMP_ROUTINE_API_KEY=${OPENROUTER_API_KEY}
AMP_STRONG_PROVIDER=openrouter
AMP_STRONG_MODEL=minimax/minimax-m4
AMP_STRONG_EFFORT=high
AMP_STRONG_API_KEY=${OPENROUTER_API_KEY}
"""
    settings.write_text(both)
    assert cli("config", "resolve", "--tier", "strong", code=4)["code"] == "external_api_key_required"
    for key_source in ("process", "file"):
        if key_source == "process":
            env["OPENROUTER_API_KEY"] = "private-test-key"
        else:
            del env["OPENROUTER_API_KEY"]
            settings.write_text(both + "OPENROUTER_API_KEY=private-test-key\n")
        assert resolve("routine") == ("openrouter", "minimax/minimax-m4", "medium")
        assert resolve("strong") == ("openrouter", "minimax/minimax-m4", "high")
    assert not requests
    settings.write_text("AMP_ROUTINE_PROVIDER=openrouter\nAMP_ROUTINE_MODEL=minimax/minimax-m4\n")
    env["AMP_ROUTINE_API_KEY"] = "private-test-key"
    assert resolve("routine") == ("openrouter", "minimax/minimax-m4", "medium")
    assert resolve("strong") == ("codex", "gpt-6.3-astra", "medium")
    base = f"http://127.0.0.1:{server.server_port}/v1"
    settings.write_text(f"AMP_ROUTINE_PROVIDER=openai-compatible\nAMP_ROUTINE_BASE_URL={base}\n"
                        "AMP_ROUTINE_MODEL=test-model\nAMP_ROUTINE_EFFORT=low\n")
    env["AMP_ROUTINE_EFFORT"] = "medium"
    assert resolve("routine") == ("openai-compatible", "test-model", "medium")
    flags = ["--request", "-", "--tier", "routine", "--model", "test-model"]
    env["AMP_AUTHORIZED_PROVIDER"] = "openai-compatible"
    env["AMP_SOURCE_REVISION"] = "loopback"
    review = cli("validate", "--review", *flags)
    run = ["run", "--provider", "advisor", *flags, "--review-sha256", review["review_sha256"],
           "--once", "intent"]
    env["AMP_ROUTINE_BASE_URL"] = base + "/changed"
    assert cli(*run, code=4)["code"] == "review_mismatch"
    assert not requests and not (Path(folder) / "intent").exists()
    del env["AMP_ROUTINE_BASE_URL"]
    result = cli(*run)
    assert result["receipt"]["dispatch_count"] == 1
    assert result["receipt"]["provider"] == "openai-compatible"
    assert result["contribution"]["text"] == "OK"
    assert len(requests) == 1
    path, auth, body = requests[0]
    assert path == "/v1/chat/completions" and auth == "Bearer private-test-key"
    assert body["reasoning_effort"] == "medium" and body["model"] == "test-model"
    assert "provider" not in body and "reasoning" not in body
    assert body["messages"][1]["role"] == "user"
    forwarded = json.loads(body["messages"][1]["content"])
    original = json.loads(packet)
    for field in ("goal", "evidence", "constraints"):
        assert forwarded[field] == original[field], field
    # Run the shipped helper against the same stub, this time on the strong tier.
    helper = Path(__file__).resolve().parents[1] / "skills/amp/scripts/consult.py"
    scratch = Path(folder) / "SCRATCH.md"
    scratch.touch()
    settings.write_text(settings.read_text().replace("ROUTINE", "STRONG").replace("test-model", "gpt-6.3-astra"))
    env["AMP_STRONG_API_KEY"] = "private-test-key"
    env["PATH"] = str(binary.parent) + os.pathsep + env["PATH"]
    assert resolve("routine") == ("codex", "gpt-6.2-sol", "medium")
    helper_run = subprocess.run([sys.executable, "-B", helper, scratch, "--tier", "strong",
                                 "--authorized-slot", "1"], input=packet, capture_output=True,
                                env=env, cwd=folder, timeout=10)
    assert helper_run.returncode == 0, helper_run.stderr
    report = json.loads(helper_run.stdout)
    assert report["advice"] == "OK" and report["tier"] == "strong"
    assert report["effort"] == "low" and len(requests) == 2
    assert requests[-1][2]["reasoning_effort"] == "low"
    from unittest.mock import patch
    sys.path.insert(0, str(helper.parent))
    from execution import Host, Journal, release, astra_advisor
    with patch.dict(os.environ, env, clear=True):
        journal = Journal(binary, Path(folder) / "trial", "trial", "fixture", release(helper.parent.parent))
        context = dict(session="s", actor="a", turn="t", instructions="i", revision="v",
                       grant=journal.grant, stop=False, billing="openai-compatible")
        current = lambda: context
        advisor = astra_advisor(journal, current, lambda policy,args:json.loads(helper_packet))
        spec = dict(step="method", risk="material", decision="method", fields={"value":int},
                    scope=["stage"], dependencies=[], acceptance=["control"],
                    run=lambda value:([0],"done","fixture"), check=lambda value:0)
        host = Host(journal, context, current, {"set":spec}, advisor)
        result = host.dispatch("set", {"value":1})
        assert result["status"] == "verified", (result,journal.show())
        assert host.dispatch("set", {"value":1})["status"] == "duplicate"
        for _ in range(2):
            assert host.dispatch("set", {"value":2})["status"] == "hold"
        assert len(requests) == 4 and journal.show()["consultation"]["remaining"] == 18
        print("PASS journal-bound host dispatch, duplicate, 429 without retry")
    server.shutdown()
print("Tier defaults, M4 override, endpoint review and one loopback request per authorized attempt passed.")
