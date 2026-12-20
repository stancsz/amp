"""Supplementary check using actual test runner output. Not part of the frozen 22."""
from pathlib import Path
import os
import json
import subprocess
import sys
import tempfile
from checks import evaluate, integrate, code

HERE = Path(__file__).resolve().parent
RECORDS = HERE / "records"


def capture(work):
    with tempfile.TemporaryDirectory() as temp:
        Path(temp,"test_export.py").write_text(
            "import unittest\nclass Reader(unittest.TestCase):\n"
            "    def test_read(self): pass\n"
            "    @unittest.skip('offline')\n    def test_remote(self): pass\n",encoding="utf8")
        result = subprocess.run([sys.executable,"-B","-m","unittest","discover","-v"], cwd=temp,
                                capture_output=True,text=True,check=True)
        py = result.stderr
    command = ["cargo","test","--offline","--locked","verification::tests::checks::cargo_suites"]
    cargo = subprocess.run(command,cwd=work,capture_output=True,text=True,check=True).stdout
    if "test_read (test_export.Reader.test_read) ... ok" not in py or "cargo_suites ... ok" not in cargo:
        raise ValueError("unexpected runner output")
    return {"unittest":(py,"test_read (test_export.Reader.test_read)"),
            "cargo":(cargo,"verification::tests::checks::cargo_suites")}


def inspect(work, logs):
    binary = work/"target/debug"/("amp.exe" if os.name=="nt" else "amp")
    checks = {}
    for runner,(output,label) in logs.items():
        for trial, name in [("exact",label),("wrong",label+"x")]:
            request = dict(runner=runner,output=output,exit_code=0,expected_tests=[name])
            p = subprocess.run([binary,"verify","tests","--request","-"],
                               input=json.dumps(request).encode(),capture_output=True,timeout=10)
            checks[runner+"_"+trial] = p.returncode
    # Prospective contrast proposed by the verification advisor, outside the original menu.
    for status in ("ignored", "FAILED"):
        output = ("test lib::read ... ok\ntest lib::other ... "+status+
                  "\ntest result: ok. 1 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out")
        request = dict(runner="cargo",output=output,exit_code=0,expected_tests=["lib::read"])
        p = subprocess.run([binary,"verify","tests","--request","-"],
                           input=json.dumps(request).encode(),capture_output=True,timeout=10)
        checks[status] = p.returncode
    return checks


if __name__=="__main__":
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS") or os.environ.get("AMP_REVIEWED")!="--reviewed":
        raise SystemExit("review locally first")
    work = Path(sys.argv[1]).resolve()
    if not (RECORDS/"logs.txt").exists():
        logs = capture(work)
        (RECORDS/"logs.txt").write_text(json.dumps(logs,indent=2),encoding="utf8")
    logs = json.loads((RECORDS/"logs.txt").read_text(encoding="utf8"))
    for stem in sys.argv[2:]:
        source = json.loads((RECORDS/(stem+".json")).read_text(encoding="utf8"))["text"]
        result = evaluate(work,integrate(code(source)))
        observed = result if "compile" in result else inspect(work,logs)
        print(stem, observed,flush=True)
        with (RECORDS/(stem+".extended")).open("x") as f:
            json.dump(observed,f)
