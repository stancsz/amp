"""M7C. Observe actual process identity, test selection and guarded execution."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(os.environ.get("AMP_BIN", ROOT / "target/debug/amp")).resolve()
if os.name == "nt":
    BIN = BIN.with_suffix(".exe")


class Evidence(unittest.TestCase):
    def verify(self, kind, packet, code, reason):
        p = subprocess.run([BIN, "verify", kind, "--request", "-"],
                           input=json.dumps(packet).encode(), capture_output=True, check=False)
        self.assertEqual(p.returncode, code, p.stdout)
        self.assertEqual(json.loads(p.stdout)["reason"], reason)

    def test_process(self):
        # The child reports the image loaded by the OS independently of argv[0].
        probe = """
import ctypes,sys,os
if os.name == 'nt':
    path = ctypes.create_unicode_buffer(32768)
    if not ctypes.windll.kernel32.GetModuleFileNameW(None,path,len(path)):
        raise OSError('module path')
    print(path.value,flush=True)
elif sys.platform == 'darwin':
    path = ctypes.create_string_buffer(32768)
    size = ctypes.c_uint32(len(path))
    if ctypes.CDLL(None)._NSGetExecutablePath(path,ctypes.byref(size)):
        raise OSError('module path')
    print(os.fsdecode(path.value),flush=True)
else:
    print(os.readlink('/proc/self/exe'),flush=True)
sys.stdin.readline()
"""
        with subprocess.Popen([sys.executable, "-c", probe], stdout=subprocess.PIPE,
                              stdin=subprocess.PIPE, text=True) as child:
            try:
                image = child.stdout.readline().strip()
                self.assertIsNone(child.poll())
                digest = hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()
                request = dict(expected_path=sys.executable, observed_path=image, expected_sha256=digest)
                self.verify("artifact", request, 0, "path_and_digest_match")
                other = hashlib.sha256(BIN.read_bytes()).hexdigest()
                self.verify("artifact", dict(request, expected_sha256=other), 1, "digest_mismatch")
                self.verify("artifact", dict(request, observed_path=str(BIN)), 1, "path_mismatch")
            finally:
                child.communicate("\n", timeout=10)

    def test_guard_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "test_sample.py").write_text(
                "import unittest\nclass Sample(unittest.TestCase):\n"
                "    def test_export(self): pass\n"
                "    def test_export_copy(self): pass\n", encoding="utf8")
            request = root / "proof.json"
            marker = root / "launched"
            guard = dict(preflight=[str(BIN), "verify", "tests", "--request", str(request)],
                         broad=[sys.executable, "-c", "open('launched','x').close()"])
            for pattern, code in (("missing", 1), ("export_copy", 1), ("test_export", 0)):
                p = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-v",
                                    "-k", pattern], cwd=root, capture_output=True, text=True)
                packet = dict(runner="unittest", output=p.stdout+p.stderr, exit_code=p.returncode,
                              expected_tests=["test_export (test_sample.Sample.test_export)"])
                if pattern == "export_copy":
                    self.assertEqual(p.returncode, 0)
                    self.verify("tests", packet, 1, "expected_tests_missing")
                request.write_text(json.dumps(packet), encoding="utf8")
                result = subprocess.run([BIN, "guard", "--request", "-"], cwd=root,
                                        input=json.dumps(guard).encode(), capture_output=True, timeout=15)
                self.assertEqual(result.returncode, code, result.stdout)
                self.assertEqual(marker.exists(), code == 0)

    def test_cargo(self):
        text = ("test library::export ... ok\n"
                "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out")
        request = dict(runner="cargo", exit_code=0, output=text, expected_tests=["library::export"])
        self.verify("tests", request, 0, "tests_passed")
        self.verify("tests", dict(request, expected_tests=[]), 2, "invalid_request")
        self.verify("tests", dict(request, expected_tests=["export"]), 1, "expected_tests_missing")
        self.verify("tests", dict(request, output=text.replace(" ... ok"," ... ignored")),
                    1, "expected_tests_missing")
        ignored = text.replace(" ... ok", " ... ignored").replace("1 passed", "0 passed").replace("0 ignored", "1 ignored")
        strict = dict(request, single_suite=True)
        self.verify("tests", strict, 0, "tests_passed")
        self.verify("tests", dict(strict, output=ignored), 1, "no_tests_executed")
        for joined in (text + "\n" + ignored, ignored + "\n" + text):
            self.verify("tests", dict(strict, output=joined), 1, "multiple_suites")
            self.verify("tests", dict(request, output=joined), 0, "tests_passed")


if __name__ == "__main__":
    unittest.main()
