import unittest
import tempfile
import json
from pathlib import Path

import workspace
import review
import review_usage


class Gate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.s = self.d / "SCRATCH.md"
        self.s.write_text("## Outcomes\n- [x] test | measured")
        self.log = self.d / "rollout-test.jsonl"
        self.f = self.d / "image.png"
        self.f.write_bytes(b"test")

    def test_completion(self):
        (self.d / "review.json").write_text("{}")
        for mode in (None, []):
            self.assertEqual(workspace.remaining(self.s, mode), 2)
        (self.d / "review.json").write_text('{"plan":{"risk":"routine"}}')
        self.assertEqual(workspace.remaining(self.s), 0)

    def test_changed_render(self):
        state = dict(
            plan={"risk": "visual"}, sample=dict(files=[str(self.f)], nonce="a")
        )
        old = review.ticket(self.d, state, "sample")
        self.f.write_bytes(b"new")
        self.assertNotEqual(old, review.ticket(self.d, state, "sample"))

    def test_child_or_wrong_model(self):
        for source, model, ok in [
            ("vscode", "gpt-6.3-astra", True),
            ({"subagent": {}}, "gpt-6.3-astra", False),
            ("cli", "gpt-6-luna", False),
        ]:
            rows = [
                dict(type="session_meta", payload=dict(source=source)),
                dict(type="turn_context", payload=dict(model=model)),
                dict(
                    type="response_item",
                    payload=dict(
                        role="assistant", content=[dict(text="TOKEN observation")]
                    ),
                ),
            ]
            self.log.write_text("".join(json.dumps(x) + "\n" for x in rows))
            if ok:
                self.assertEqual(review.receipt(self.log, "TOKEN"), "TOKEN observation")
            else:
                with self.assertRaises(ValueError):
                    review.receipt(self.log, "TOKEN")

    def test_meter(self):
        usage = dict(
            input_tokens=50, cached_input_tokens=30, output_tokens=5, total_tokens=55
        )
        self.log.write_text(
            json.dumps(
                dict(
                    type="token_usage_record",
                    payload=dict(
                        thread_id="t",
                        turn_id="a",
                        response_id="x",
                        model="m",
                        usage=usage,
                    ),
                )
            )
        )
        self.assertEqual(
            review_usage.meter([self.log, self.log])[0]["total_tokens"], 55
        )


if __name__ == "__main__":
    unittest.main()
