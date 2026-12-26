import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

import dory_guard as guard


def number(fmt, n):
    return struct.pack("<" + fmt, n)


def string(s):
    data = s.encode()
    return number("Q", len(data)) + data


def fixture(fields):
    data = b"GGUF" + number("I", 3) + number("Q", 0) + number("Q", len(fields) + 1)
    for key, value in fields:
        data += string(key)
        if isinstance(value, str):
            data += number("I", 8) + string(value)
        else:
            data += number("I", 4) + number("I", value)
    return data + string("tokenizer.test") + number("I", 9) + number("I", 8) + number("Q", 2) + string("a") + string("b")


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.gguf"
        self.fields = [("general.architecture", "dory2"),
                       ("general.name", "NVIDIA Dory2.0 4B"), ("dory2.num_loops", 4)]

    def test_metadata_and_validation(self):
        self.path.write_bytes(fixture(self.fields))
        fields = guard.metadata(self.path)
        guard.validate(fields, guard.OFFICIAL_SHA256)
        with self.assertRaises(ValueError):
            guard.validate(fields, "0" * 64)

    def test_reject_alias_missing_and_wrong_loops(self):
        fields = dict(self.fields)
        for changes in ({"general.architecture": "qwen3"}, {"general.name": "Qwen3"},
                        {"dory2.num_loops": 1}, {"dory2.num_loops": True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                guard.validate({**fields, **changes}, guard.OFFICIAL_SHA256)
        for key in fields:
            with self.subTest(missing=key), self.assertRaises(ValueError):
                guard.validate({k: v for k, v in fields.items() if k != key}, guard.OFFICIAL_SHA256)

    def test_reject_duplicates_and_truncation(self):
        for data in (fixture(self.fields + [self.fields[0]]), fixture(self.fields)[:-1], b"bad"):
            self.path.write_bytes(data)
            with self.assertRaises((ValueError, struct.error)):
                guard.metadata(self.path)

    def test_cli_rejects_synthetic_even_with_matching_metadata(self):
        self.path.write_bytes(fixture(self.fields))
        proc = subprocess.run([sys.executable, "-B", guard.__file__, str(self.path)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("SHA-256", proc.stderr)


if __name__ == "__main__":
    unittest.main()
