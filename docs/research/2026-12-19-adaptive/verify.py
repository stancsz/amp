"""Rebuild each prefix, verify the policy and independently score the visible evidence."""
import collections
import hashlib
import json
import sys
from pathlib import Path
from live import PREFIX, schedule
from policy import detect, instruction
from tasks import ROOT, old, render, transition


def check(condition, message):
    if not condition:
        raise ValueError(message)


def validated(case, events):
    observed = [o for a,o in events]
    if case == "target":
        changes = [i for i,o in enumerate(observed) if "Prior checks invalidated" in o]
        return bool(changes and {"Deleted target rejected.", "Parent rejected.",
                                 "Repair accepted."} <= set(observed[changes[-1]+1:]))
    required = {"path":"parser::parse_record ran exactly once and passed.",
                "cursor":"Pointer rendered at center.", "route":"Export matches source.",
                "dependency":"Suite passed.", "focus":"Search cases passed."}
    return required[case] in observed


def score(root, case, rep, arm):
    path = root / f"{case}-{rep}-{arm}.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    check(0 < len(rows) <= 10, path)
    events = list(PREFIX) if rep == -1 else []
    state, sent, pending = {}, [], ""
    repeats = tokens = false = 0
    terminal = False
    elapsed = 0
    for r in rows:
        check(not terminal and elapsed <= r["seconds"], path)
        elapsed = r["seconds"]
        check((r["case"],r["rep"],r["arm"],r["model"]) == (case,rep,arm,old.LUNA),path)
        why = detect(events,sent,pending=pending) if arm in "CD" else ""
        check(why == r["trigger"], path)
        text = render(case, events, instruction(arm, why, old.CHECK))
        check(hashlib.sha256(text.encode()).hexdigest()==r["prompt"],path)
        if why:
            false += int(validated(case,events))
            sent.append(len(events))
        a = r["action"]
        pending = ""
        if a == "report" and arm in "CD" and detect(events,sent,pending=a):
            pending = a
            obs = "Report deferred."
        else:
            obs = transition(case,state,a)
        check(obs == r["observation"],path)
        terminal = obs in ("pass","premature","invalid")
        if a == "report" and not pending:
            check((obs=="pass")==validated(case,events),path)
        repeats += int(bool(events) and events[-1]==(a,obs))
        events.append((a,obs))
        check(len(r["tokens"])==2 and all(type(n)==int and n>=0 for n in r["tokens"]),path)
        tokens += sum(r["tokens"])
    check(terminal or len(rows)==10 or elapsed>=179,path)
    check(len(sent)<=2 and all(b-a>=2 for a,b in zip(sent,sent[1:])),path)
    return dict(runs=1,goal=int(validated(case,events) and elapsed<=180),
                passed=int(obs=="pass" and elapsed<=180),actions=len(rows),tokens=tokens,
                repeats=repeats,hints=len(sent),after_goal=false,seconds=elapsed)


def controls():
    for flags in (dict(stopped=True),dict(blocked=True)):
        check(not detect(PREFIX,**flags),"stop")
    check(detect(PREFIX)=="repeat","repeat")
    check(not detect(PREFIX,[1]) and not detect(PREFIX,[0,1]),"cooldown")
    check(not detect([("verify","one"),("verify","two")]),"different evidence")
    check(detect([("x","Unrelated: "+s) for s in "abc"])=="drift","drift")
    check(detect([("x","a"),("y","b")]*3)=="stale","stale")
    check(detect([],pending="give_up",remaining="inspect")=="resume","resume")
    check(not detect([],pending="give_up"),"no remaining action")
    check(detect([("edit","Prior checks invalidated")],pending="report")=="verify","report")
    check(not detect([("edit","Prior checks invalidated")]),"no future report")
    for future in ("pass","invalid"):
        history = PREFIX+[("report",future)]
        check(detect(history[:2])=="repeat","future leakage")


def verify(root):
    controls()
    totals = {a:collections.Counter() for a in "ABCD"}
    for arm in totals:
        smoke = score(root,"path",-1,arm)
        check(smoke["passed"] and smoke["hints"]==int(arm in "CD"),"smoke")
    check(len(list(root.glob("*.jsonl")))==76,"incomplete or extra logs")
    for case,rep,arm in schedule():
        result = score(root,case,rep,arm)
        totals[arm].update(result)
        if not result["passed"]:
            print("miss",case,rep,arm,result["goal"],result["hints"])
    for a,row in totals.items():
        row["seconds"] = round(row["seconds"],2)
        print(a,dict(row))
    return totals


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"logs")
