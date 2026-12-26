import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import confirmation
import grade_confirmation
import score_confirmation as score


class ConfirmationTests(unittest.TestCase):
    def test_bounds(self):
        self.assertAlmostEqual(score.upper(15, 0), 1 - .025**(1/15))
        self.assertAlmostEqual(score.lower(15, 15), .025**(1/15))
        self.assertFalse(score.paired_quality({"x/dory": {"grade": "resolved"},
            "x/luna": {"grade": "resolved"}}, ["x"])["noninferior"])

    def test_image_allowlist(self):
        self.assertEqual(grade_confirmation.image_for(
            "swebench/sweb.eval.x86_64.a_1776_b:latest", {"a__b": "digest"}), "digest")
        with self.assertRaises(ValueError):
            grade_confirmation.image_for("other", {})

    def test_resume_and_partial(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            prompts = root / "prompts.json"
            prompts.write_text(json.dumps([{"instance_id": i, "repo": "r", "base_commit": "c",
                "problem_statement": "p"} for i in ("a", "b")]), encoding="utf8")
            protocol = root / "protocol.json"
            protocol.write_text(json.dumps({"files": {}, "prompts_sha256":
                hashlib.sha256(prompts.read_bytes()).hexdigest(), "eligible": ["a", "b"],
                "images": {"a": "image", "b": "image"}}), encoding="utf8")
            calls = []
            def fake(args):
                ident = json.loads(args.prompts.read_text())[0]["instance_id"]
                arm = next(iter(confirmation.repair.ARMS))
                calls.append((ident, arm))
                p = args.work / (ident + "-" + arm)
                p.mkdir(parents=True)
                (p / "patch.diff").write_bytes(b"patch")
                args.trace.write_bytes(b"trace")
            with patch.object(confirmation.repair, "run", side_effect=fake):
                confirmation.run(protocol, prompts, root / "runs", root / "amp")
                confirmation.run(protocol, prompts, root / "runs", root / "amp")
                self.assertEqual(calls, [(i, a) for i in ("a", "b") for a in ("dory", "luna")])
                (root / "runs/a-dory/complete.json").unlink()
                with self.assertRaisesRegex(ValueError, "partial group"):
                    confirmation.run(protocol, prompts, root / "runs", root / "amp")


if __name__ == "__main__":
    unittest.main()
