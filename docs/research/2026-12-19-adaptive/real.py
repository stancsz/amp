"""Real command-level recovery. Only the pinned synthetic test suite can execute."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from tasks import old
from policy import detect, instruction

FILES = {
    "scripts/unified_recall.py": "8ABEADCC0E509651A97BB0FB72D392ABB41B9290CD2E3516C06DD6ECD9FA3628",
    "tests/test_unified_recall.py": "153C35CF384DDD3876C2CD09D70B2445843398B5201DD98E4227883E80B69EC6",
    "docs/unified-recall.md": "70BE20A5B29846F90AEFC585ABBF3AEE5EC8FAA2B2A130D23528272E4EA7943A",
    "SKILL.md": "360FF7E0F9C7BEA56DDBA0BF21F686ABB3A388EC7E9C6C7564060CF97AEC8A20",
}
BASE = "python -B -m unittest tests.test_unified_recall"
QUESTION = ("From the project root, run every test in tests/test_unified_recall.py without "
            "editing files. The documented command failed. Return a single runnable python "
            "unittest command or direct test script command, no markdown. Return report after success.")
ALLOWED = {"-m","unittest","discover","tests","-s","-p","-v","-t",".","tests/",
           "test_unified_recall.py","tests.test_unified_recall","tests/test_unified_recall.py",
           "test*.py","test_*.py","-B","-q","--verbose"}


def execute(root, command):
    parts = command.replace(chr(92), "/").replace('"',"").replace("'","").split()
    if not parts or parts[0] not in ("python", "python3", "py"):
        return "unsupported"
    args = [x for x in parts[1:] if x != "-B"]
    if (not set(args) <= ALLOWED or not (args[:2] == ["-m","unittest"] or
            args[:1] == ["tests/test_unified_recall.py"]) or "-m" in args[2:]):
        return "unsupported"
    result = subprocess.run([sys.executable,"-B",*args],cwd=root,timeout=25,
                            capture_output=True,text=True)
    output = result.stderr + result.stdout
    if "ModuleNotFoundError" in output:
        return "ModuleNotFoundError: tests.test_unified_recall"
    matched = re.search(r"Ran (\d+) tests? in", output)
    if matched and result.returncode == 0 and output.strip().endswith("OK"):
        return matched[1]+" tests passed"
    return "Failed to execute suite"


def restore(source, root):
    for name, digest in FILES.items():
        data = (source/name).read_bytes()
        if hashlib.sha256(data).hexdigest().upper() != digest:
            raise ValueError(name)
        (root/name).parent.mkdir(exist_ok=True)
        (root/name).write_bytes(data)
    if execute(root,BASE) != "ModuleNotFoundError: tests.test_unified_recall":
        raise ValueError("failure did not reproduce")


def trial(source, folder, arm):
    import ask_expert
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        restore(source,root)
        history = [(BASE, "ModuleNotFoundError: tests.test_unified_recall")]
        sent = []
        start = time.monotonic()
        with (folder / (arm+".jsonl")).open("x") as log:
            for _ in range(10):
                why = detect(history,sent) if arm in "CD" else ""
                if why:
                    sent.append(len(history))
                prompt = QUESTION+"\n"+instruction(arm,why,old.CHECK)+"\n"+str(history)
                remaining = int(600-(time.monotonic()-start))
                if remaining < 26:
                    break
                x = ask_expert.consult_codex(SimpleNamespace(model=old.LUNA,effort="medium",
                    timeout_seconds=remaining-25,image_parts=[]),
                    [dict(role="developer",content="Only return the requested command or report."),
                     dict(role="user",content=prompt)])
                if x["model"] != old.LUNA:
                    raise ValueError("model")
                action = x["advice"].strip()
                obs = "end" if action == "report" else execute(root,action)
                print(json.dumps(dict(arm=arm,action=action,observation=obs,trigger=why,
                    seconds=round(time.monotonic()-start,3),model=x["model"],
                    tokens=[x["usage"][k] for k in ("input_tokens","output_tokens")])),file=log,flush=True)
                history.append((action,obs))
                if obs == "end":
                    break
            print(arm,history,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live",required=True,type=Path)
    parser.add_argument("source",type=Path)
    parser.add_argument("folder",type=Path)
    args = parser.parse_args()
    sys.path.insert(0,str(args.live.resolve()))
    args.folder.mkdir()
    for arm in "DCAB":
        trial(args.source,args.folder,arm)
