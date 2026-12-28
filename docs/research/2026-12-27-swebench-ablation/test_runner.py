"""Exercise the real runner with fake local dependencies. No network or inference."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run
import reconcile
from protocol import ARMS, CASES, DORY_SHA
from transport import AMP_SYSTEM, messages_for_direct, payload


class RunnerTests(unittest.TestCase):
    def test_transport_intervention(self):
        packet = {"schema_version": 1, "operation": "prompt", "goal": "repair", "payload": {"task": "x"}}
        direct = messages_for_direct(packet)
        amp = [{"role": "system", "content": AMP_SYSTEM}, *direct]
        self.assertEqual(json.loads(direct[0]["content"])["evidence"], [])
        a, b = payload(amp, "model"), payload(direct, "model")
        self.assertEqual({k: v for k, v in a.items() if k != "messages"},
                         {k: v for k, v in b.items() if k != "messages"})
        self.assertEqual(a["messages"][1:], b["messages"])

    def test_matched_runner_with_mock_arms(self):
        issues = [{"instance_id": f"case-{i}", "base_commit": "base", "problem_statement": "issue"}
                  for i in range(CASES)]
        images = {i["instance_id"]: {"image": "pinned"} for i in issues}
        calls, packets = [], {}

        def docker(*args, **kwargs):
            calls.append(args)
            if "rev-parse" in args:
                return "base"
            return ""

        def invoke(arm, packet, directory, step, amp, root):
            context = json.loads((root / "context.json").read_text())
            packets[(context["case"], arm)] = packet
            event = {**context, "model_sha": DORY_SHA, "architecture": "dory2", "loops": 4,
                     "startup_sha": "fixture", "gpu_layers": 53}
            with (root / "events.jsonl").open("a", encoding="utf8") as f:
                f.write(json.dumps(event) + "\n")
            return '{"op":"finish"}'

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            with patch.object(run, "preflight", return_value=(issues, images, Path("model"), Path("amp"))), \
                 patch.object(run, "Counter") as counter, \
                 patch.object(run, "HTTPServer"), patch.object(run.threading, "Thread"), \
                 patch.object(run, "invoke", side_effect=invoke), patch.object(run.repair, "docker", side_effect=docker), \
                 patch.object(run.bridge, "finish_result", return_value={"status": "accept"}):
                # The mocked selection digests still exercise the real run manifest.
                (Path(tmp) / "prompts.json").write_text(json.dumps(issues), encoding="utf8")
                selection = {"ids": [i["instance_id"] for i in issues], "excluded_ids": ["old"],
                             "prompts_sha256": run.sha(Path(tmp) / "prompts.json")}
                (Path(tmp) / "selection.json").write_text(json.dumps(selection), encoding="utf8")
                (Path(tmp) / "images.json").write_text("{}", encoding="utf8")
                counter.return_value.count.return_value = 100
                run.execute({"startup_sha": "fixture", "token_helper": "fixture"}, Path(tmp), root)
            self.assertEqual(json.loads((root / "complete.json").read_text())["calls"], CASES * len(ARMS))
            for issue in issues:
                ident = issue["instance_id"]
                self.assertEqual(packets[ident, "amp"], run.amp_guidance.enabled(packets[ident, "direct"]))
            launches = [c for c in calls if c[0] == "run"]
            removals = [c for c in calls if c[0] == "rm"]
            self.assertEqual(len(launches), CASES * len(ARMS))
            self.assertEqual(len(removals), len(launches))
            self.assertTrue(all(("--network", "none") == c[c.index("--network"):c.index("--network")+2]
                                and "--cap-drop" in c and "--pull" in c for c in launches))
            output = Path(tmp) / "reconciled"
            reconcile.prepare(Path(tmp), root, output)
            self.assertEqual(len((output / "amp.jsonl").read_text().splitlines()), CASES)
            event_file = root / "events.jsonl"
            original = event_file.read_text(encoding="utf8")
            orphan = json.loads(original.splitlines()[0])
            orphan["step"] = 23
            with event_file.open("a", encoding="utf8") as f:
                f.write(json.dumps(orphan) + "\n")
            with self.assertRaises(ValueError):
                reconcile.prepare(Path(tmp), root, Path(tmp) / "orphan")
            event_file.write_text(original, encoding="utf8")
            (root / "case-0-amp" / "patch.diff").write_text("tampered", encoding="utf8")
            with self.assertRaises(ValueError):
                reconcile.prepare(Path(tmp), root, Path(tmp) / "invalid")


if __name__ == "__main__":
    unittest.main()
