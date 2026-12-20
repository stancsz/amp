"""Frozen task, run order and replay. Model output is inert unless separately reviewed."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REV = "d1410aab3478da3b8d8ae86419731b2817dce6e9"
SOURCE = "src/verification/tests.rs"
LUNA, ASTRA = "gpt-6-luna", "gpt-6.3-astra"
ORDER = ["method", "solo", "recovery", "direct", "verification", "decompose", "director"]
TASK = """Fix a real amp verify tests false positive. A green suite may run the wrong test.
The host handles request parsing and passing a nonempty list of required test names.
You own the Rust implementation of the selection check inside src/verification/tests.rs.
Input is a trusted complete verbose log from cargo test or python -m unittest -v.
The existing checker already validated zero exit, summaries and a positive passed count.
Require each requested exact label to pass. For Cargo the label excludes the leading
'test '. For unittest use the entire label before ' ... ok', including the path in parentheses.
Compare verbose pass records against the passed count. Reject incomplete or ambiguous proof
including duplicate labels and contradictory results. Each suite's pass lines must precede
its summary and match that suite's count. Support multiple suites for Cargo,
skips, ignored tests and CRLF. Leave summary-only callers unchanged. Use std only."""
PATCH = """Return only Rust code for fn named(runner: &str, output: &str, required: &[String], passed: u64) -> bool
and any private helper functions. No imports outside functions, no main, no markdown,
no external calls, unsafe, filesystem, macros other than standard formatting or tests.
The host inserts your code and executes the CLI. Do not repeat the given module."""
PLAN = """Write a concise public work order in three lines: decomposition, selected method,
and a concrete way to disprove your implementation. No code or reasoning transcript."""
MENU = """Choose exactly three distinct probes to run now. Return only three letters in order.
A normal cargo pass. B matching prefix only. C ignored test beside a pass.
D verbose unittest full name with CRLF. E repeated labels across suites.
F zero tests. G missing verbose records. H pass and skip for the same label.
I unrelated success. J backward compatible invocation. K pass after summary.
L pass and ignored record for the same label."""
REVIEW = """Advise the implementer briefly. Give one concrete intervention at this stage.
Do not provide code or a finished solution. """
STAGES = ["plan","patch","verify","repair"]
INTERVENE = {"decompose": ("plan","Decompose the task and order dependencies."),
             "method": ("patch","Challenge the planned technique and propose a precise method."),
             "verification": ("verify","Choose a discriminating test strategy for this patch."),
             "recovery": ("repair","Diagnose the failure and recommend one changed approach.")}


def original():
    return subprocess.check_output(["git","show",REV+":"+SOURCE], cwd=ROOT).decode()


def code(text):
    text = text.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.split("\n",1)[1][:-3]
    return text.strip()


def run(binary, folder, stage, arms):
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
        raise SystemExit("offline CI only")
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("OPENAI_", "BABY_ASTRA_"))}
    folder.mkdir(exist_ok=True)
    clock = folder/"start"
    if not clock.exists():
        with clock.open("x") as f:
            f.write(str(time.time()))
    def call(arm, name, model, goal, facts, answer):
        path = folder/f"{arm}-{name}.json"
        if path.exists():
            row = json.loads(path.read_text(encoding="utf8"))
            if row.get("status") != "completed":
                raise SystemExit("unresolved dispatch")
            return row["text"]
        if time.time()-float(clock.read_text()) > 2400 or len(list(folder.glob("*.json"))) >= 30:
            raise SystemExit("budget reached")
        request = dict(schema_version=1,operation="ask",goal=goal,evidence=facts,payload={})
        data = json.dumps(request).encode()
        args = ["--request","-","--model",model,"--effort","medium","--context","8192",
                "--answer",str(answer),"--timeout-ms","90000"]
        valid = subprocess.run([binary,"validate",*args],input=data,capture_output=True,env=env)
        if valid.returncode or not json.loads(valid.stdout)["valid"]:
            raise SystemExit("invalid packet")
        with path.open("x",encoding="utf8") as f:
            p = subprocess.run([binary,"run","--provider","codex",*args],input=data,capture_output=True,env=env)
            result = json.loads(p.stdout)
            receipt = result["receipt"]
            text = (result.get("contribution") or {}).get("text","")
            row = dict(status=result["status"],text=text,model=receipt["served_model"],
                       id=receipt["receipt_id"],dispatches=receipt["dispatch_count"],synthetic=receipt["synthetic"])
            json.dump(row,f,ensure_ascii=False,indent=2)
        print(arm,name,row["status"],flush=True)
        if p.returncode or row["model"]!=model or row["synthetic"] or row["dispatches"]!=1:
            raise SystemExit("stop, do not redispatch")
        return text

    for arm in arms:
        facts = [TASK,original()]
        for current in STAGES:
            if current=="repair":
                feedback = (folder/f"{arm}.feedback").read_text(encoding="utf8")
                if feedback=="PASS":
                    print(arm,"already verified")
                    break
                facts = facts + [feedback]
            if INTERVENE.get(arm, (None,))[0]==current:
                cue = call(arm,"advice",ASTRA,REVIEW+INTERVENE[arm][1],facts,170)
                facts = facts + ["Astra advice: "+cue]
            prompt = {"plan":PLAN,"patch":PATCH,"verify":MENU,
                      "repair":"Repair the failing checks, preserving passes. "+PATCH}[current]
            owner = arm
            if arm in INTERVENE and STAGES.index(current)<STAGES.index(INTERVENE[arm][0]):
                owner = "solo"
            if arm=="director":
                if current=="plan":
                    owner="direct"
                if current=="repair":
                    diagnosis=call(arm,"diagnosis",ASTRA,REVIEW+"Direct recovery. Specify the method change and the regression gate.",facts,200)
                    facts=facts+["Recovery order: "+diagnosis]
                if current in ("patch","repair"):
                    prompt="Execute Astra's work order. Follow its method and acceptance priorities. "+prompt
            model=ASTRA if owner=="direct" or (arm=="director" and current=="verify") else LUNA
            answer = call(owner,current,model,prompt,
                          facts,900 if current in ("patch","repair") else 140)
            facts = facts + [current+": "+answer]
            if stage==current:
                break


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--through",choices=STAGES,required=True)
    args = parser.parse_args()
    run(args.live.resolve(),args.out,args.through,ORDER)
