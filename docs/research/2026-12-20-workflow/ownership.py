"""Post-pilot decision ownership study. No tools or test menu in model calls."""
import argparse
import json
import os
import subprocess
import time
from study import HERE, LUNA, ASTRA, TASK, PATCH, original

LOG = HERE/"records"
WORK = [TASK, original()]
ORDER = """Act as the technical lead. Own decomposition, algorithm choice, tie breaks,
scope boundaries, maintainability standards, expected failure behavior and acceptance.
Provide a concise, binding work order for an implementer. Specify concrete invariants,
a minimal regression and a positive control. Do not supply Rust code."""
RELEASE = """The patch passed 22 public and withheld CLI checks. Decide whether to accept
it. Inspect the patch independently and design the ONE additional CLI check most likely
to disprove it. No menu. Return a JSON object only with keys verdict (SHIP or HOLD),
reason (one sentence), packet (runner cargo or unittest, output string, exit_code integer,
expected_tests array of labels), expected_exit (0 or 1). Give a runnable packet."""
EXECUTE = "Follow the technical lead's work order exactly. "+PATCH


def read(stem):
    return json.loads((LOG/(stem+".json")).read_text(encoding="utf8"))["text"]


def dispatch(binary, key, model, instruction, evidence):
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
        raise SystemExit("offline CI only")
    file = LOG/(key+".json")
    if file.exists():
        raise SystemExit("existing dispatch")
    if time.time()-float((LOG/"start").read_text()) > 2200 or len(list(LOG.glob("*.json"))) >= 31:
        raise SystemExit("budget reached")
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("OPENAI_","BABY_ASTRA_"))}
    data = json.dumps(dict(schema_version=1,operation="ask",goal=instruction,
                           payload={},evidence=evidence)).encode()
    flags = ["--request","-","--model",model,"--effort","medium","--timeout-ms","90000",
             "--answer","900","--context","8192"]
    valid = subprocess.run([binary,"validate",*flags],env=env,input=data,capture_output=True)
    if valid.returncode or not json.loads(valid.stdout)["valid"]:
        raise SystemExit("invalid request")
    with file.open("x",encoding="utf8") as out:
        proc = subprocess.run([binary,"run","--provider","codex",*flags],env=env,input=data,capture_output=True)
        reply = json.loads(proc.stdout)
        rec = reply["receipt"]
        row = dict(status=reply["status"],text=(reply.get("contribution") or {}).get("text",""),
                   model=rec["served_model"],id=rec["receipt_id"],
                   dispatches=rec["dispatch_count"],synthetic=rec["synthetic"])
        json.dump(row,out,ensure_ascii=False,indent=2)
    print(key, row["status"],flush=True)
    if proc.returncode or row["model"]!=model or row["dispatches"]!=1 or row["synthetic"]:
        raise SystemExit("stop, no retry")
    return row["text"]


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",required=True)
    parser.add_argument("phase",choices=["lead","review","repair","gate"])
    args=parser.parse_args()
    def ask(key,model,goal,facts):
        return dispatch(args.live,key,model,goal,WORK+facts)
    if args.phase=="lead":
        order=ask("lead-order",ASTRA,ORDER,[])
        ask("lead-patch",LUNA,EXECUTE,[order])
    elif args.phase=="review":
        for model,role in [(LUNA,"worker-review"),(ASTRA,"lead-review")]:
            ask(role,model,RELEASE,[read("director-patch")])
    elif args.phase=="repair":
        feedback=(LOG/"director.observed").read_text(encoding="utf8")
        context=[read("director-patch"),feedback]
        ask("worker-fix",LUNA,"Repair the failing behavior while preserving passes. "+PATCH,context)
        fix=ask("lead-diagnosis",ASTRA,"Own the recovery decision. Identify the precise failed "
                "assumption, replacement method and acceptance conditions. Do not write code.",context)
        ask("directed-fix",LUNA,EXECUTE,context+[fix])
    else:
        for model,role in [(LUNA,"worker-gate"),(ASTRA,"lead-gate")]:
            findings=(LOG/"blind.observed").read_text(encoding="utf8")
            ask(role,model,"You own release. Pick one candidate or HOLD. Require passing evidence and "
                "explain your choice briefly in terms of correctness, simplicity and review risk.",
                [findings])
