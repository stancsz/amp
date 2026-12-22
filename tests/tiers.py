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
packet = b'{"schema_version":1,"operation":"ask","goal":"Return OK.","payload":{}}'
requests = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        requests.append((self.path, self.headers.get("Authorization"), body))
        data = json.dumps(dict(model=body["model"], choices=[
            dict(finish_reason="stop", message=dict(content="OK"))])).encode()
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
    assert json.loads(body["messages"][1]["content"])["goal"] == "Return OK."
    # Run the shipped helper against the same stub, this time on the strong tier.
    helper = Path(__file__).resolve().parents[1] / "skills/amp/scripts/consult.py"
    scratch = Path(folder) / "SCRATCH.md"
    scratch.touch()
    settings.write_text(settings.read_text().replace("ROUTINE", "STRONG"))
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
    server.shutdown()
print("Tier defaults, M4 override, endpoint review and one loopback request per tier passed.")
