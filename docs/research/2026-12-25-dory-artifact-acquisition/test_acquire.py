import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import acquire


class Response:
    def __init__(self, data, status=b"206", code=0):
        self.stdout = io.BytesIO(data)
        self.stderr = io.BytesIO(status)
        self.code = code

    def wait(self):
        return self.code

    def poll(self):
        return self.code


class AcquisitionTests(unittest.TestCase):
    def test_range_writes_only_requested_offset(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "partial"
            path.write_bytes(b"............")
            with patch.object(acquire, "SIZE", 12), patch.object(acquire, "CHUNK", 4), \
                    patch.object(acquire.subprocess, "Popen", return_value=Response(b"abcd")) as popen:
                acquire.fetch(path, 4)
            self.assertEqual(path.read_bytes(), b"....abcd....")
            self.assertIn("4-7", popen.call_args.args[0])

    def test_rejects_full_response_and_truncated_range(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "partial"
            for response in (Response(b"abcd", b"200"), Response(b"ab"), Response(b"abcd", code=1)):
                path.write_bytes(b"............")
                with patch.object(acquire, "SIZE", 12), patch.object(acquire, "CHUNK", 4), \
                        patch.object(acquire.subprocess, "Popen", return_value=response):
                    with self.assertRaises(ValueError):
                        acquire.fetch(path, 4)

    def test_no_download_without_explicit_flag(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch("sys.argv", ["acquire.py", temp]), patch.object(acquire.subprocess, "Popen") as popen:
                with self.assertRaises(SystemExit):
                    acquire.main()
                popen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
