"""No live grant. Use isolated homes and non-secret, synthetic key values."""
from review import ASK, BIN
from pathlib import Path
import json
import os
import tempfile
import subprocess

with tempfile.TemporaryDirectory() as home:
    env = {k:v for k,v in os.environ.items()
           if not k.startswith(("AMP_", "OPENAI_", "BABY_ASTRA_", "OPENROUTER_"))}
    env.update(HOME=home, USERPROFILE=home, CODEX_HOME=home, AMP_TELEMETRY="0")
    def cli(*flags, fail=False):
        result = subprocess.run([BIN, *flags], input=json.dumps(ASK).encode(), env=env,
                                cwd=home, capture_output=True, timeout=5)
        assert b"fixture-secret" not in result.stdout + result.stderr
        assert (result.returncode != 0) == fail, result.stdout
        return json.loads(result.stdout)

    for tier in ("routine", "strong"):
        args = ["config", "resolve", "--tier", tier]
        assert cli(*args)["provider"] == "codex"
        for key in ("", "bad key", "\t", "é"):
            env["OPENAI_API_KEY"] = key
            assert cli(*args, fail=True)["code"] == "invalid_openai_api_key"
        env.update(OPENAI_API_KEY="fixture-secret", AMP_SOURCE_REVISION="old")
        route = cli(*args)
        assert route["provider"] == "openai-api" and route["provider_source"] == "key_present"
        assert cli(*args, "--provider", "codex")["provider_source"] == "cli"
        settings = Path(home) / ".env"
        settings.write_text(f"AMP_{tier.upper()}_PROVIDER=codex\n")
        assert cli(*args)["provider_source"] == "home"
        settings.unlink()
        flags = ["--model", route["model"], "--request", "-"]
        review = cli("validate", "--review", *flags)
        assert review["provider"] == "openai-api"
        run = ["run", "--provider", "advisor", *flags, "--once", "intent",
               "--review-sha256", review["review_sha256"]]
        for change in ({}, {"AMP_SOURCE_REVISION":"new"}, {"OPENAI_API_KEY":"fixture-secret2"},
                       {"AMP_ROUTINE_PROVIDER":"codex"}):
            before = env.copy()
            env.update(change)
            rejected = cli(*run, fail=True)
            assert rejected["code"] == ("review_mismatch" if change else "billing_authorization_required"), rejected
            assert rejected["receipt"]["dispatch_count"] == 0 and not (Path(home)/"intent").exists()
            env = before
        del env["AMP_SOURCE_REVISION"]
        env["AMP_AUTHORIZED_PROVIDER"] = "openai-api"
        unbound = cli("validate", "--review", *flags)
        denied = cli(*run[:-1], unbound["review_sha256"], fail=True)
        assert denied["code"] == "revision_bound_review_required" and denied["receipt"]["dispatch_count"] == 0
        del env["AMP_AUTHORIZED_PROVIDER"], env["OPENAI_API_KEY"]
        print(tier, "PASS routing, invalid keys, pins, revision and billing, zero dispatch")
