import unittest
from diagnose import json_shape, summarize


class DiagnosticTests(unittest.TestCase):
    def test_json_shapes(self):
        self.assertEqual(json_shape('{"op":"list"}'), "single_json")
        self.assertEqual(json_shape('{"op":"list"} {"op":"list"}'), "concatenated_objects")
        self.assertEqual(json_shape('{"op":"list"}trailing'), "other_invalid")
        self.assertEqual(json_shape('[]{}'), "other_invalid")
        self.assertEqual(json_shape(''), "other_invalid")

    def test_failure_is_not_a_tool_error(self):
        result = summarize([{"step": 0, "status": "failed", "exit_code": 5,
                             "receipt": {"outcome": "failed", "dispatch_count": 1}}])
        self.assertEqual(result["tool_or_parse_errors"], {})
        self.assertEqual(result["dispatch_failures"][0]["dispatch_count"], 1)
        self.assertFalse(result["dispatch_failures"][0]["served_model_present"])


if __name__ == "__main__":
    unittest.main()
