"""Offline checks for shared feedback and existing action limits."""
import json
import unittest
from unittest.mock import patch

import contract_bridge as bridge


class BridgeTests(unittest.TestCase):
    def test_feedback_then_repair_for_either_arm(self):
        for arm in ("dory", "luna"):
            with self.subTest(arm=arm), patch.object(bridge.syntax, "check_container", return_value=[]):
                responses = iter([[{"error": "public patch contract failed"}], []])
                def docker(*args):
                    return json.dumps(next(responses))
                state = bridge.FinishGuard()
                self.assertTrue(state.action())
                self.assertEqual(bridge.finish_result(state, docker, "python", arm)["status"], "feedback")
                self.assertTrue(state.action())
                self.assertEqual(bridge.finish_result(state, docker, "python", arm)["status"], "accept")

    def test_limits(self):
        state = bridge.FinishGuard()
        with patch.object(bridge.syntax, "check_container", return_value=[]):
            def fail(*args):
                return '[{"error":"public patch contract failed"}]'
            self.assertEqual([bridge.finish_result(state, fail, "python", "task")["status"]
                              for _ in range(3)], ["feedback", "feedback", "blocked"])
        self.assertEqual(sum(state.action() for _ in range(25)), 24)


if __name__ == "__main__":
    unittest.main()
