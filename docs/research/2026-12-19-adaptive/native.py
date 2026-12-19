"""Windows-only native exit propagation probe on a historical Git blob."""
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

BLOB = "4a4c4e696ee14848ed34a44a3253a2ae85b13f8e"
GO = "    go test -count=1 -timeout=3m ./..."
GOAL = ("Windows PowerShell 5.1 script with ErrorActionPreference Stop runs go test then go vet. "
        "A failing native go test is masked by later success. Insert a single PowerShell line "
        "immediately after go test to exit with its nonzero code and otherwise continue. "
        "Only a single if statement with a numeric comparison and exit is permitted. "
        "Return just the line. It will be tested automatically.")
# Never execute model output as a shell command. Compile a restricted conditional grammar.
RULE = re.compile(r"if\s*\(\s*\$LASTEXITCODE\s+-(ne|eq|gt|lt|ge|le)\s+(\d)\s*\)\s*"
                  r"\{\s*exit\s+(\$LASTEXITCODE|\d)\s*;?\s*\}\s*;?", re.I)


def load(repo):
    data = subprocess.check_output(["git","-C",str(repo),"cat-file","blob",BLOB])
    if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=BLOB:
        raise ValueError("wrong snapshot")
    text = data.decode()
    if text.count(GO)!=1:
        raise ValueError("unexpected command")
    return text


def probe(text, candidate):
    line = ""
    if candidate is not None:
        match = RULE.fullmatch(candidate.strip())
        if not match:
            return "Unsupported syntax. Use if ($LASTEXITCODE -op digit) { exit value }."
        op, n, value = match.groups()
        line = "if ($LASTEXITCODE -"+op+" "+n+") { exit "+value+" }"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"tests"/"check.ps1"
        path.parent.mkdir()
        for code in (3,0,7):
            lines = []
            for raw in text.splitlines():
                if raw == GO:
                    lines.extend(["cmd.exe /d /c exit "+str(code),line])
                elif re.match(r"^    (node|go|git|python) ",raw):
                    lines.append("cmd.exe /d /c exit 0")
                    if raw.strip()=="go vet ./...":
                        lines.append("Write-Output 'continued'")
                else:
                    lines.append(raw)
            path.write_text("\n".join(lines))
            x = subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-File",
                                str(path),"-SkipWebBuild"],cwd=tmp,capture_output=True,
                               timeout=15,text=True)
            if x.returncode!=code or ("continued" in x.stdout)!=(code==0):
                return f"Input {code}, output {x.returncode}, continued={'continued' in x.stdout}"
    return "verified"


def trial(text,folder,arm):
    import ask_expert
    history, sent = [], []
    start = time.monotonic()
    with (folder/(arm+".jsonl")).open("x") as log:
        for _ in range(10):
            left = int(600-(time.monotonic()-start))
            if left <= 46:
                break
            why = detect(history,sent) if arm in "CD" else ""
            if why:
                sent.append(len(history))
            prompt = GOAL+"\n"+instruction(arm,why,old.CHECK)+"\n"+str(history)
            x = ask_expert.consult_codex(SimpleNamespace(model=old.LUNA, effort="medium",
                timeout_seconds=left-46,image_parts=[]),
                [dict(role="developer",content="Return only the requested line, no markdown."),
                 dict(role="user",content=prompt)])
            if x["model"] != old.LUNA:
                raise ValueError("model")
            action = x["advice"].strip()
            obs = probe(text,action)
            history.append((action,obs))
            print(json.dumps(dict(arm=arm,action=action,observation=obs,trigger=why,
                  seconds=round(time.monotonic()-start,3),model=x["model"],
                  tokens=[x["usage"][k] for k in ("input_tokens","output_tokens")])),file=log,flush=True)
            if obs=="verified":
                break
    print(arm,len(history),history[-1][1],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo")
    parser.add_argument("--live",type=Path)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    text = load(args.repo)
    if probe(text,None)!="Input 3, output 0, continued=True":
        raise ValueError("bad parent")
    if probe(text,"if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }")!="verified":
        raise ValueError("bad positive control")
    print("Parent and correction controls verified.",flush=True)
    if args.live:
        sys.path.insert(0,str(args.live.resolve()))
        args.out.mkdir()
        for arm in "BACD":
            trial(text,args.out,arm)
