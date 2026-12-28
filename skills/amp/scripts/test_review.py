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
            ("cli", "gpt-6-luna", True),
            ({"subagent": {}}, "gpt-6-luna", False),
            ("cli", "unrelated-astra", False),
            ("exec", "gpt-7.2.1-luna", True),
            ("cli", "gpt-5-astra", True),
            ("cli", "gpt-6-luna-extra", False),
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

    def test_mixed_turn_models(self):
        rows = [
            dict(type="session_meta", payload=dict(source="vscode")),
            dict(type="turn_context", payload=dict(model="other-model")),
            dict(type="response_item", payload=dict(role="assistant", content=[dict(text="TOKEN wrong")])),
            dict(type="turn_context", payload=dict(model="gpt-6-luna")),
            dict(type="response_item", payload=dict(role="assistant", content=[dict(text="TOKEN right")])),
        ]
        self.log.write_text("".join(json.dumps(x) + "\n" for x in rows[:3]), encoding="utf8")
        with self.assertRaises(ValueError):
            review.receipt(self.log, "TOKEN")
        self.log.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf8")
        self.assertEqual(review.receipt(self.log, "TOKEN"), "TOKEN right")

    def test_linked_approval(self):
        state = dict(plan={"risk": "shared"}, sample=dict(
            files=[str(self.f)], nonce="test", format=2))
        path, data = review.receipt_file(self.d, state, "sample")
        path.parent.mkdir()
        path.write_text(json.dumps(data), encoding="utf8")
        link = "[" + data["digest"][-4:] + "](" + review.receipt_link(path) + ")"
        def log(line):
            rows = [
                dict(type="session_meta", payload=dict(source="vscode")),
                dict(type="turn_context", payload=dict(model="gpt-6.3-astra")),
                dict(type="response_item", payload=dict(
                    role="assistant", content=[dict(text=line)])),
            ]
            self.log.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf8")
        line = "**AMP · Sample ✓** Continuous silhouette. " + link
        log(line)
        self.assertEqual(review.approve(self.log, self.d, state, "sample"), line)
        rows = [json.loads(x) for x in self.log.read_text(encoding="utf8").splitlines()]
        rows[1]["payload"]["model"] = "gpt-6-luna"
        self.log.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf8")
        self.assertEqual(review.approve(self.log, self.d, state, "sample"), line)
        compact = line.replace(" " + link, "。" + link)
        log(compact)
        self.assertEqual(review.approve(self.log, self.d, state, "sample"), compact)
        log(line.replace(review.receipt_link(path), review.receipt_link(path.parent / "wrong.json")))
        with self.assertRaises(ValueError):
            review.approve(self.log, self.d, state, "sample")
        log(line.replace("Sample", "Final"))
        with self.assertRaises(ValueError):
            review.approve(self.log, self.d, state, "sample")
        log(line)
        path.write_text("{}", encoding="utf8")
        with self.assertRaises(ValueError):
            review.approve(self.log, self.d, state, "sample")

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
