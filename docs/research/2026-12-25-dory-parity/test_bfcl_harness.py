import json
import unittest

import bfcl_harness as b
import bfcl_review as review
import bfcl_plan as plan


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.allowed = {"lookup": {"parameters": {"properties": {"key": {"type": "string"}}}}}

    def test_decode(self):
        self.assertIsNone(b.decode('{"done":true}', self.allowed))
        self.assertEqual(b.decode('{"calls":[{"name":"lookup","arguments":{"key":"x"}}]}',
                                  self.allowed), ["lookup(key='x')"])
        for value in ['{"done":false}', '{"done":true,"done":true}',
                      '{"calls":[{"name":"open","arguments":{}}]}',
                      '{"calls":[{"name":"lookup","arguments":{"__class__":"x"}}]}']:
            with self.assertRaises((ValueError, TypeError)):
                b.decode(value, self.allowed)

    def test_history_and_visibility(self):
        entry = {"involved_classes": ["A"], "question": [
            [{"role": "user", "content": "first"}], [{"role": "user", "content": "future"}]],
            "initial_config": {"secret": "never disclose"}}
        docs = {"A": [{"name": "lookup", "description": "Look up",
                       "parameters": self.allowed["lookup"]["parameters"]}]}
        action = json.dumps({"calls": [{"name": "lookup", "arguments": {"key": "x"}}]})
        history = [{"turn": 0, "action": action, "result": ['{"value": 1}']}] * 2
        compact = b.compact_history(history)
        self.assertNotIn("previously_requested_identical_calls", compact[0])
        self.assertIn("previously_requested_identical_calls", compact[1])
        packet = str(b.packet(entry, docs, 0, history))
        self.assertNotIn("never disclose", packet)
        self.assertNotIn("future", packet)
        self.assertIn("first", packet)
        b.compact_history([{"turn": 0, "action": '{"calls":null}', "result": []}])

    def test_review_is_counted_and_can_request_more_tools(self):
        self.assertEqual(review.transition("act", None), ("review", False))
        self.assertEqual(review.transition("review", ["lookup()"]), ("act", False))
        self.assertEqual(review.transition("review", None), ("act", True))

    def test_plan_and_observations(self):
        source = '{"calls":[{"name":"make_plan","arguments":{"steps":["Inspect result"]}}]}'
        self.assertEqual(plan.parse_plan(source), ["Inspect result"])
        with self.assertRaises(ValueError):
            plan.parse_plan('{"done":true}')
        history = [{"phase": "plan", "turn": 0, "action": source, "result": []},
                   {"phase": "act", "turn": 0, "action": '{"calls":[{"name":"lookup","arguments":{}}]}',
                    "result": ['{"value":1}']}]
        self.assertEqual(plan.observations(history)[0]["observed"], [{"value": 1}])
        self.assertEqual(len(plan.observations(history)), 1)


if __name__ == "__main__":
    unittest.main()
