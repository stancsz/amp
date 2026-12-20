"""Local cross-check after manual inspection of each candidate and both probes."""
import json
import os
from pathlib import Path
import subprocess
import sys
from checks import evaluate, integrate, failures, code
from real_logs import inspect
from ownership import LOG, read

CANDIDATES = ["direct-patch","director-patch","lead-patch","decompose-patch",
              "solo-patch","solo-repair","method-patch","method-repair","recovery-repair","verification-repair"]
EXPECTED = dict(unittest_exact=0,unittest_wrong=1,cargo_exact=0,cargo_wrong=1,ignored=0,FAILED=1)


def proposals():
    for owner in ("worker","lead"):
        review = json.loads(code(read(owner+"-review")))
        yield owner,review["packet"],review["expected_exit"]


def test(work,stem,body=None):
    actual=evaluate(work,integrate(code(read(stem)) if body is None else body))
    if "compile" in actual:
        print(stem,actual)
        with (LOG/(stem+".cross")).open("x") as f:
            json.dump(dict(base=actual),f)
        return
    observed=inspect(work,json.loads((LOG/"logs.txt").read_text(encoding="utf8")))
    binary = work/"target/debug"/("amp.exe" if os.name=="nt" else "amp")
    recommendations={}
    for owner,packet,expected in proposals():
        p=subprocess.run([binary,"verify","tests","--request","-"],input=json.dumps(packet).encode(),
                         capture_output=True,timeout=10)
        recommendations[owner]=dict(actual=p.returncode,expected=expected)
    data=dict(base=actual,extra=observed,proposals=recommendations)
    with (LOG/(stem+".cross")).open("x") as f:
        json.dump(data,f)
    print(stem,failures(actual),observed,recommendations,flush=True)


if __name__=="__main__":
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS") or os.environ.get("AMP_REVIEWED")!="--reviewed":
        raise SystemExit("manual review required")
    for candidate in sys.argv[2:] or CANDIDATES:
        test(Path(sys.argv[1]).resolve(),candidate)
