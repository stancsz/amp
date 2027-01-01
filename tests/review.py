"""Offline skill controls. Only the synthetic provider can be dispatched."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BIN = Path(os.environ.get("AMP_BIN", ROOT / "target/debug/amp")).resolve()
if os.name == "nt":
    BIN = BIN.with_suffix(".exe")
MODEL = "gpt-6.3-astra"
ASK = dict(schema_version=1, operation="ask", payload={},
           goal="Objective: Explain a regression.\nProposed approach: Compare the two builds.\nUnresolved question: What changed?",
           evidence=["Only the new build times out."], constraints=["Use offline logs only."])


class Review(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("BABY_ASTRA_", "AMP_", "OPENAI_", "CODEX_"))}
        self.env.update(HOME=folder.name, USERPROFILE=folder.name, CODEX_HOME=folder.name, AMP_SOURCE_REVISION="test-rev")
        self.review = self.validate("--model", MODEL)["review_sha256"]
        self.once = ["--once", "intent"]

    def cli(self, *args, data=None, codes=(0,)):
        packet = json.dumps(data).encode() if data is not None else None
        p = subprocess.run([BIN, *args], cwd=self.home, env=self.env, input=packet,
                           capture_output=True, timeout=10)
        self.assertIn(p.returncode, codes, (p.stdout, p.stderr))
        result = json.loads(p.stdout)
        if result.get("code") == "unsupported_audio":
            self.assertIn(b"Nothing was sent", p.stderr)
        return result

    def validate(self, *args):
        return self.cli("validate", "--provider", "fake", "--review", "--request", "-", *args, data=ASK)

    def dispatch(self, *args, data=ASK, codes=(0,)):
        return self.cli("run", "--provider", "fake", "--model", MODEL, "--request", "-",
                        "--review-sha256", self.review, *args, data=data, codes=codes)

    def rejected(self, reason, *args, data=ASK):
        result = self.dispatch(*args, data=data, codes=(4,))
        self.assertEqual((result["code"], result["receipt"]["dispatch_count"]), (reason, 0))

    def test_mandatory_review(self):
        self.rejected("marker_required")
        self.assertEqual(self.cli("run","--provider","fake","--request","-",*self.once,
                                  data=ASK,codes=(4,))["code"],"review_required")
        self.rejected("review_mismatch", *self.once, data=dict(ASK, goal="Changed"))
        self.rejected("unsupported_fixture", *self.once, "--fixture", "bad")
        self.assertFalse((self.home / "intent").exists())
        self.assertTrue(self.dispatch(*self.once)["receipt"]["synthetic"])

    def test_same_size_order_and_privacy(self):
        self.env["AMP_TELEMETRY"] = "1"
        a, b = self.home / "one.txt", self.home / "two.txt"
        a.write_bytes(b"row A")
        b.write_bytes(b"row B")
        files = ["--attach", a, "--attach", b]
        self.review = self.validate("--model", MODEL, *files)["review_sha256"]
        self.rejected("review_mismatch", *self.once, "--attach", b, "--attach", a)
        self.rejected("review_mismatch", *self.once)
        a.write_bytes(b"row C")
        self.rejected("review_mismatch", *self.once, *files)
        a.write_bytes(b"row A")
        result = self.dispatch(*self.once, *files)
        self.assertNotIn(self.review, json.dumps(result))
        self.assertFalse((self.home / ".amp").exists())
        for file in [self.home / "intent"]:
            for private in [self.review, a.name, "row A", ASK["goal"]]:
                self.assertNotIn(private, file.read_text())

    def test_concurrent_and_torn_marker(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.dispatch(*self.once, codes=(0, 4)), range(4)))
        self.assertEqual(sum(r["receipt"]["dispatch_count"] for r in results), 1)
        winner, = [r for r in results if r["status"] == "completed"]
        marker = self.home / "intent"
        self.assertEqual(marker.read_text().strip(), winner["receipt_id"])
        marker.write_bytes(b"")
        self.rejected("consultation_spent", *self.once)

    def test_spent_after_failure(self):
        self.dispatch(*self.once, "--fixture", "timeout", codes=(7,))
        self.rejected("consultation_spent", *self.once)

    def test_settings(self):
        self.assertEqual(self.cli("route")["provider"], "codex")
        self.env["OPENAI_API_KEY"] = "offline-canary"
        self.assertEqual(self.cli("route")["provider"], "openai-api")
        self.assertEqual(self.cli("route", "--provider", "codex", codes=(4,))["code"], "provider_mismatch")
        for flag, value in [("--provider","ollama"), ("--tier","routine"), ("--model","gpt-6-luna")]:
            self.cli("route", flag, value, codes=(4,))
        for key in ("AMP_ROUTINE_PROVIDER", "AMP_STRONG_BASE_URL", "BABY_ASTRA_MODEL", "OPENAI_BASE_URL"):
            self.env[key] = "legacy"
            self.assertIn("legacy_provider", self.cli("route", codes=(4,))["code"])
            del self.env[key]
            path = self.home / ".env"
            path.write_text("export " + key + "=legacy")
            self.assertIn("legacy_provider", self.cli("route", codes=(4,))["code"])
            path.unlink()
        for invalid in ("", " ", "bad key"):
            self.env["OPENAI_API_KEY"] = invalid
            self.assertEqual(self.cli("route", codes=(4,))["code"], "invalid_openai_api_key")

    def test_live_preflight_only(self):
        def review():
            return self.cli("validate","--review","--request","-",data=ASK)["review_sha256"]

        def denied(digest, code):
            obj = self.cli("run","--request","-",*self.once,"--review-sha256",digest,
                           data=ASK,codes=(4,))
            self.assertEqual((obj["code"],obj["receipt"]["dispatch_count"]),(code,0))
            self.assertFalse((self.home / "intent").exists())

        codex = review()
        denied(codex, "billing_authorization_required")
        self.env["AMP_AUTHORIZED_PROVIDER"] = "codex"
        denied(codex,"codex_login_required")
        self.env["OPENAI_API_KEY"] = "dummy"
        denied(codex, "review_mismatch")
        api = review()
        denied(api, "billing_authorization_required")
        self.env["OPENAI_API_KEY"] = "other"
        denied(api, "review_mismatch")
        self.env["OPENAI_API_KEY"] = "dummy"
        self.env["AMP_SOURCE_REVISION"] = "changed"
        denied(api,"review_mismatch")
        del self.env["AMP_SOURCE_REVISION"]
        denied(api,"revision_bound_review_required")
        self.env["AMP_SOURCE_REVISION"] = "test-rev"
        del self.env["OPENAI_API_KEY"]
        denied(api, "review_mismatch")
        self.assertEqual(self.cli("validate","--review","--request","-",data=dict(ASK,goal="help"),
                                  codes=(4,))["code"],"insufficient_context")

    def test_media(self):
        root = ROOT / "docs/research/2026-12-19-initial-pilot/fixtures"
        image = ["--attach", root / "visual/cue.png"]
        media = [*image, "--attach", root / "audio/speech.wav"]
        check = ["validate","--review","--request","-"]
        obj = self.cli(*check,*media,data=ASK)
        self.assertEqual([item["kind"] for item in obj["attachments"]],["image","audio"])
        self.assertEqual(obj["provider"],"codex")
        self.env["OPENAI_API_KEY"]="dummy"
        self.assertEqual(self.cli(*check,*image,data=ASK)["provider"], "openai-api")
        self.assertEqual(self.cli(*check,*media,data=ASK,codes=(4,))["code"],"unsupported_audio")
        obj = self.cli("run","--request","-",*self.once,"--review-sha256",obj["review_sha256"],
                       *media,data=ASK,codes=(4,))
        self.assertEqual((obj["code"],obj["receipt"]["dispatch_count"]),("unsupported_audio",0))
        self.assertFalse((self.home / "intent").exists())
        self.review = self.validate(*media)["review_sha256"]
        self.assertTrue(self.dispatch(*self.once,*media)["receipt"]["synthetic"])

    def test_bad_attachments(self):
        for filename in ("auth.json","a.png","a.wav","a.txt","a.mp4"):
            (self.home / filename).write_bytes(bytes([255]))
            self.cli("validate","--provider","fake","--review","--request","-","--attach",filename,
                     data=ASK,codes=(4,))

if __name__ == "__main__":
    unittest.main()
