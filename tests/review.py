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
    def test_context_preflight(self):
        result = subprocess.run([sys.executable, "-B", ROOT / "tests/tiers.py", BIN, "--context-only"],
                                check=True, capture_output=True, text=True)
        self.assertIn("Codex context preflight passed.", result.stdout)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("BABY_ASTRA_")}
        self.env.update(HOME=folder.name, USERPROFILE=folder.name, CODEX_HOME=folder.name, AMP_TELEMETRY="0")
        self.review = self.validate("--model", MODEL)["review_sha256"]
        self.once = ["--once", "intent"]
        self.seq = 0

    def cli(self, *args, data=None, codes=(0,)):
        packet = json.dumps(data).encode() if data is not None else None
        p = subprocess.run([BIN, *args], cwd=self.home, env=self.env, input=packet,
                           capture_output=True, timeout=10)
        self.assertIn(p.returncode, codes, (p.stdout, p.stderr))
        return json.loads(p.stdout)

    def validate(self, *args):
        return self.cli("validate", "--provider", "fake", "--review", "--request", "-", *args, data=ASK)

    def dispatch(self, *args, data=ASK, codes=(0,)):
        return self.cli("run", "--provider", "fake", "--model", MODEL, "--request", "-",
                        "--review-sha256", self.review, *args, data=data, codes=codes)

    def rejected(self, reason, *args, data=ASK):
        result = self.dispatch(*args, data=data, codes=(4,))
        self.assertEqual((result["code"], result["receipt"]["dispatch_count"]), (reason, 0))

    def add(self, kind, **fields):
        self.seq += 1
        return self.cli("task", "append", "journal", "--request", "-",
                        data=dict(seq=self.seq, event=dict(kind=kind, **fields)))

    def start(self):
        self.add("start", objective="Check delivery", outcomes=[dict(id="file", checks=["file.open=yes"])])
        self.once += ["--journal", "journal"]

    def test_model_and_profile(self):
        for key in ("BABY_ASTRA_MODEL", "BABY_ASTRA_ASK_MODEL"):
            self.env[key] = "gpt-6-luna"
            self.assertEqual(self.validate()["model"], "gpt-6-luna")
            self.assertEqual(self.validate("--model", MODEL)["review_sha256"], self.review)
            result = self.cli("run", "--provider", "fake", "--request", "-", "--review-sha256",
                              self.review, *self.once, data=ASK, codes=(4,))
            self.assertEqual(result["code"], "review_mismatch")
        self.rejected("review_mismatch", *self.once, "--answer", "123")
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
        for file in [self.home / ".amp/telemetry.jsonl", self.home / "intent"]:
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

    def test_interrupted_before_result(self):
        self.start()
        self.add("consult_intent", receipt="lost", final_review=False)
        state = self.cli("task", "show", "journal")
        self.assertEqual(state["consultation"]["allowance"], "unknown")
        self.rejected("consultation_spent", *self.once)
        self.assertEqual(self.add("observe", fact="file.open=yes", source="reader", version=1)["decision"],
                         "COMPLETE")

    def test_budget_across_resumes(self):
        self.start()
        for i in range(20):
            self.dispatch("--journal", "journal", "--once", str(i))
            self.seq += 2
            state = self.cli("task", "show", "journal")
            self.assertEqual(state["consultation"]["remaining"], 19 - i)
        self.rejected("consultation_spent", *self.once)
        self.add("reserve")
        self.add("observe", fact="file.open=yes", source="reader", version=1)
        self.dispatch(*self.once, "--final-review")
        self.rejected("consultation_spent", "--journal", "journal", "--once", "extra", "--final-review")

    def test_reservation_pause_and_timeout(self):
        self.start()
        self.assertEqual(self.add("reserve")["consultation"]["allowance"], "reserved")
        self.dispatch("--once", "early", "--journal", "journal")
        self.seq += 2
        self.rejected("review_not_ready", *self.once, "--final-review")
        self.add("pause")
        self.rejected("paused", *self.once, "--final-review")
        self.add("resume")
        state = self.add("observe", fact="file.open=yes", source="reader", version=1)
        self.assertEqual(state["next"], {"final_review": True})
        result = self.dispatch(*self.once, "--final-review", "--fixture", "timeout", codes=(7,))
        state = self.cli("task", "show", "journal")
        self.assertEqual(state["decision"], "BLOCKED")
        self.assertEqual(state["consultation"]["receipt"], result["receipt_id"])
        self.assertEqual(state["consultation"]["allowance"], "unknown")
        self.rejected("consultation_spent", "--journal", "journal", "--once", "different", "--final-review")

    def test_synthetic_answer_cannot_complete_review(self):
        self.start()
        self.add("reserve")
        self.add("observe", fact="file.open=yes", source="reader", version=1)
        self.dispatch(*self.once, "--final-review")
        state = self.cli("task", "show", "journal")
        self.assertEqual(state["consultation"]["allowance"], "spent")
        self.assertEqual(state["decision"], "BLOCKED")

    def test_observed_review_requires_confirmation(self):
        self.start()
        self.add("reserve")
        self.add("observe", fact="file.open=yes", source="reader", version=1)
        self.add("consult_intent", receipt="fixture", final_review=True)
        state = self.add("consult_result", receipt="fixture", status="completed", synthetic=False)
        self.assertEqual(state["next"], {"verify_review": "fixture"})
        self.assertEqual(self.add("reviewed", receipt="fixture")["decision"], "COMPLETE")
        self.assertEqual(self.add("change", target="other")["decision"], "COMPLETE")
        self.add("change", target="file")
        state = self.add("observe", fact="file.open=yes", source="reader", version=2)
        self.assertEqual(state["next"], {"verify_review": "fixture"})
        self.assertEqual(state["consultation"]["allowance"], "spent")
        self.assertEqual(self.add("reviewed", receipt="fixture")["decision"], "COMPLETE")


if __name__ == "__main__":
    unittest.main()
