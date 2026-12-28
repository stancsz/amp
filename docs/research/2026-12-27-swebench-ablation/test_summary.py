import json
from pathlib import Path
import tempfile
import unittest

from summarize import summarize, upper


class SummaryTests(unittest.TestCase):
    def test_empty_patch_and_missing_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rec, grades, run = (root / name for name in ("rec", "grades", "run"))
            rec.mkdir()
            grades.mkdir()
            run.mkdir()
            groups = []
            for arm, empty in (("amp", True), ("direct", False)):
                folder = run / ("case-" + arm)
                folder.mkdir()
                (folder / "outcome.json").write_text(json.dumps({"calls": 0, "wall_ms": 0}))
                if empty:
                    (folder / "trace.jsonl").write_text("")
                groups.append({"case": "case", "arm": arm,
                               "status": "budget_exhausted" if empty else "infrastructure_failure_OSError",
                               "empty_patch": empty})
            (rec / "reconciliation.json").write_text(json.dumps({"groups": groups}))
            (grades / "grades.json").write_text(json.dumps({
                a: {"exit_code": 0, "reports": {}} for a in ("amp", "direct")}))
            result = summarize(run, rec, grades)
            self.assertEqual(result["arms"]["amp"]["infrastructure"], 0)
            self.assertEqual(result["arms"]["direct"]["infrastructure"], 1)
            self.assertEqual(result["paired_valid"], 0)
            groups[1]["status"] = "budget_exhausted"
            (rec / "reconciliation.json").write_text(json.dumps({"groups": groups}))
            self.assertEqual(summarize(run, rec, grades)["arms"]["direct"]["infrastructure"], 1)
            self.assertGreater(upper(0, 30), 0)


if __name__ == "__main__":
    unittest.main()
