import json
import unittest
from typed_controller import observed, prepare, resolve, normalize


class TypedControllerTests(unittest.TestCase):
    def setUp(self):
        self.allowed = {"lookup": {"parameters": {"type": "dict", "properties": {
            "id": {"type": "integer"}, "enabled": {"type": "boolean"}},
            "required": ["id"]}}}
        self.history = [{"result": ['{"records":[{"id":42}]}']}]

    def test_reference_resolves_and_validates(self):
        action = json.dumps({"calls": [{"name": "lookup", "arguments": {"id": {"$ref": "s0/0/records/0/id"}}}]})
        self.assertEqual(prepare(action, self.allowed, self.history), ["lookup(id=42)"])

    def test_missing_reference_rejected(self):
        with self.assertRaises(ValueError):
            resolve({"$ref": "s1/0/id"}, observed(self.history))

    def test_wrong_type_and_missing_required_rejected(self):
        for args in ({"id": "42"}, {}, {"id": 42, "unexpected": 1}, {"id": True}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                prepare(json.dumps({"calls": [{"name": "lookup", "arguments": args}]}), self.allowed, self.history)

    def test_repeated_call_remains_permitted(self):
        action = '{"calls":[{"name":"lookup","arguments":{"id":42}}]}'
        self.assertEqual(prepare(action, self.allowed, self.history), prepare(action, self.allowed, self.history))

    def test_done_and_bad_action(self):
        self.assertIsNone(prepare('{"done":true}', self.allowed, []))
        with self.assertRaises(ValueError):
            prepare('{"calls":[]}', self.allowed, [])

    def test_pointer_escaping(self):
        self.assertEqual(observed([{"result": ['{"a/b~c":7}']}]), {"s0/0/a~1b~0c": 7})

    def test_normalizes_native_types(self):
        self.assertEqual(normalize({"type": "float"}), {"type": "number"})


if __name__ == "__main__":
    unittest.main()
