import unittest
from unittest.mock import Mock
import preflight as p


def fixture():
    protocol = {"selected": p.CASES, "eligible": p.CASES,
                "limits": {"calls": 24, "timeout_ms": 120000},
                "controls": {i: {"passed": True} for i in p.CASES},
                "images": {i: "pinned" for i in p.CASES}}
    return protocol, {"selected": p.CASES}, [{"instance_id": i} for i in p.CASES]


def grade_if_checked(protocol, selection, prompts, identity, grader):
    p.check_before_grading(protocol, selection, prompts, identity)
    return grader()


class TestPreflight(unittest.TestCase):
    def test_wrong_model_never_reaches_grader(self):
        grader = Mock()
        for identity in ({"sha256": "3e4cb141", "architecture": "qwen3"},
                         {"sha256": p.OFFICIAL, "architecture": "qwen3", "configured_loops": 4},
                         {"sha256": p.OFFICIAL, "architecture": "dory2"},
                         {}):
            with self.assertRaises(ValueError):
                grade_if_checked(*fixture(), identity, grader)
        grader.assert_not_called()

    def test_positive_fixture(self):
        grader = Mock(return_value=True)
        self.assertTrue(grade_if_checked(*fixture(), {"sha256": p.OFFICIAL,
                       "architecture": "dory2", "configured_loops": 4}, grader))
        grader.assert_called_once()

    def test_selection_and_budget_rejected(self):
        protocol, selection, prompts = fixture()
        with self.assertRaises(ValueError):
            p.check_manifest(protocol, selection, prompts[::-1])
        protocol = {**protocol, "limits": {"calls": 25, "timeout_ms": 120000}}
        with self.assertRaises(ValueError):
            p.check_manifest(protocol, selection, prompts)


if __name__ == "__main__":
    unittest.main()
