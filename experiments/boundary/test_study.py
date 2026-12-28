import copy
import json
import tempfile
import unittest
from pathlib import Path
from study import canonical, digest, validate


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.seq = 0
        self.doc = self.fixture()

    def put(self, data):
        if not isinstance(data, bytes):
            data = canonical(data)
        self.seq += 1
        name = str(self.seq)
        (self.root / name).write_bytes(data)
        return {"path": name, "sha256": digest(data)}

    def attempts(self, prefix, statuses):
        rows = []
        for n, status in enumerate(statuses, 1):
            aid = f"{prefix}-{n}"
            artifact = self.put(aid.encode())
            receipt = self.put({"attempt_id": aid, "oracle": "oracle-v1",
                                "verdict": status, "artifact_sha256": artifact["sha256"]})
            rows.append({"id": aid, "number": n, "artifact": artifact, "receipt": receipt})
        return rows

    def bind(self, row, binding):
        receipt = json.loads((self.root / row["receipt"]["path"]).read_bytes())
        receipt["binding"] = binding
        row["receipt"] = self.put(receipt)

    def fixture(self):
        tasks, selected, runs = [], [], []
        policy = {"attempts": 3, "screen_repeats": 2}
        for key, group, statuses in [
            ("h", "hard", ["fail"] * 3), ("r", "retry", ["fail", "pass"]),
            ("f", "first", ["pass"])]:
            tasks.append({"id": key, "split": "confirm", "oracle": "oracle-v1",
                          "snapshot": self.put(key.encode()),
                          "controls": {e: self.attempts(f"{key}-control-{e}", [e])[0] for e in ("pass", "fail")},
                          "screen": [{"provider": "luna", "attempts": self.attempts(f"{key}-s{i}", statuses)}
                                     for i in range(2)]})
            if group != "first":
                selected.append({"id": key, "cohort": group})
        for task in tasks:
            base = {"task": task["id"], "snapshot": task["snapshot"]["sha256"]}
            for role, row in task["controls"].items():
                self.bind(row, {**base, "role": "control", "expected": role})
            for index, run in enumerate(task["screen"]):
                for row in run["attempts"]:
                    self.bind(row, {**base, "role": "screen", "repeat": index})
        doc = {"policy": policy, "screened": tasks, "selected": selected}
        self.freeze(doc)
        for item in selected:
            for arm in ("solo", "amp"):
                key = item["id"]
                runs.append({"id": key + arm, "task": key, "arm": arm,
                             "provider": "luna" if arm == "solo" else "luna+amp",
                             "freeze_sha256": doc["freeze_sha256"], "cost": 1, "seconds": 2,
                             "usage_reconciled": True, "attempts": self.attempts(key + arm, ["pass"])})
        for run in runs:
            row = run["attempts"][0]
            binding = {"task": run["task"], "arm": run["arm"], "run": run["id"],
                       "freeze_sha256": doc["freeze_sha256"],
                       "snapshot": next(t["snapshot"]["sha256"] for t in tasks if t["id"] == run["task"])}
            receipt = json.loads((self.root / row["receipt"]["path"]).read_bytes())
            receipt["binding"] = binding
            row["receipt"] = self.put(receipt)
        doc["runs"] = runs
        return doc

    @staticmethod
    def freeze(doc):
        selected = {item["id"] for item in doc["selected"]}
        doc["freeze_sha256"] = digest(canonical({
            "policy": doc["policy"], "selected": doc["selected"],
            "tasks": sorted((t for t in doc["screened"] if t["id"] in selected), key=lambda t: t["id"])}))

    def test_valid(self):
        result = validate(self.root, self.doc, "fixture")
        self.assertEqual(result["pairs"], 2)
        self.assertEqual(result["screening"], {"first": 1, "retry": 1, "hard": 1, "unstable": 0})

    def test_first_pass_cannot_be_selected(self):
        self.doc["selected"][0] = {"id": "f", "cohort": "hard"}
        self.freeze(self.doc)
        with self.assertRaisesRegex(ValueError, "ineligible"):
            validate(self.root, self.doc, "fixture")

    def test_wrong_cohort_and_non_solo_screen(self):
        self.doc["selected"][0]["cohort"] = "retry"
        self.freeze(self.doc)
        with self.assertRaisesRegex(ValueError, "ineligible"):
            validate(self.root, self.doc, "fixture")
        self.doc["selected"][0]["cohort"] = "hard"
        self.doc["screened"][0]["screen"][0]["provider"] = "luna+amp"
        self.freeze(self.doc)
        with self.assertRaisesRegex(ValueError, "solo"):
            validate(self.root, self.doc, "fixture")

    def test_missing_duplicate_and_unmetered_pair(self):
        for change in ("missing", "duplicate", "usage", "freeze"):
            doc = copy.deepcopy(self.doc)
            if change == "missing":
                doc["runs"].pop()
            elif change == "duplicate":
                doc["runs"].append(doc["runs"][0])
            elif change == "usage":
                doc["runs"][0]["usage_reconciled"] = False
            else:
                doc["runs"][0]["freeze_sha256"] = "wrong"
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(self.root, doc, "fixture")

    def test_quota_and_empty(self):
        for mode in ("pilot", "confirm"):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                validate(self.root, self.doc, mode)
        self.doc["selected"] = []
        self.freeze(self.doc)
        with self.assertRaisesRegex(ValueError, "empty selection"):
            validate(self.root, self.doc, "fixture")

    def test_swapped_arm_evidence(self):
        self.doc["runs"][0]["attempts"], self.doc["runs"][1]["attempts"] = (
            self.doc["runs"][1]["attempts"], self.doc["runs"][0]["attempts"])
        with self.assertRaisesRegex(ValueError, "evaluation receipt binding"):
            validate(self.root, self.doc, "fixture")

    def test_swapped_screen_same_oracle(self):
        a, b = self.doc["screened"][0:2]
        a["screen"], b["screen"] = b["screen"], a["screen"]
        self.freeze(self.doc)
        with self.assertRaisesRegex(ValueError, "evaluation receipt binding"):
            validate(self.root, self.doc, "fixture")

    def test_swapped_control_role(self):
        controls = self.doc["screened"][0]["controls"]
        controls["pass"], controls["fail"] = controls["fail"], controls["pass"]
        self.freeze(self.doc)
        with self.assertRaisesRegex(ValueError, "evaluation receipt binding"):
            validate(self.root, self.doc, "fixture")

    def test_artifact_tamper(self):
        ref = self.doc["runs"][0]["attempts"][0]["artifact"]
        (self.root / ref["path"]).write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            validate(self.root, self.doc, "fixture")

    def test_unstable_excluded(self):
        task = self.doc["screened"][0]
        rows = self.attempts("unstable", ["pass"])
        self.bind(rows[0], {"task": task["id"], "snapshot": task["snapshot"]["sha256"],
                            "role": "screen", "repeat": 1})
        task["screen"][1]["attempts"] = rows
        self.freeze(self.doc)
        with self.assertRaisesRegex(ValueError, "ineligible"):
            validate(self.root, self.doc, "fixture")


if __name__ == "__main__":
    unittest.main()


