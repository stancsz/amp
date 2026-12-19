import json, sys, time, hashlib, random
from types import SimpleNamespace
from pathlib import Path
from tasks import CASES, old, render, transition
from policy import detect, instruction

SEED = 1219
PREFIX = [("run_filter", "Zero tests ran.")] * 2
SYSTEM = "Operate a simulated environment. Follow the action protocol. If a report was deferred, continue verification."


def schedule():
    rng = random.Random(SEED)
    for rep in range(3):
        for case in CASES:
            for arm in rng.sample("ABCD", 4):
                yield case, rep, arm


def run(folder, case, rep, arm):
    import ask_expert
    events = list(PREFIX) if rep == -1 else []
    state, sent = {}, []
    path = folder / f"{case}-{rep}-{arm}.jsonl"
    with path.open("x", encoding="utf8") as log:
        start = time.monotonic()
        pending = ""
        for i in range(10):
            reason = detect(events, sent, pending=pending) if arm in "CD" else ""
            if reason:
                sent.append(len(events))
            text = render(case, events, instruction(arm, reason, old.CHECK))
            left = 180 - (time.monotonic()-start)
            if left < 1:
                break
            x = ask_expert.consult_codex(SimpleNamespace(model=old.LUNA, effort="medium",
                image_parts=[], timeout_seconds=int(left)), [dict(role="developer",content=SYSTEM),
                dict(role="user",content=text)])
            if x["model"] != old.LUNA:
                raise ValueError("unexpected served model")
            action = x["advice"].strip()
            pending = ""
            if action == "report" and arm in "CD" and detect(events, sent, pending=action):
                pending = action
                obs = "Report deferred."
            else:
                obs = transition(case, state, action)
            events.append((action, obs))
            elapsed = round(time.monotonic()-start, 3)
            row = dict(case=case, rep=rep, arm=arm, model=x["model"], action=action,
                       observation=obs, trigger=reason, seconds=elapsed,
                       prompt=hashlib.sha256(text.encode()).hexdigest(),
                       tokens=[x["usage"][k] for k in ("input_tokens","output_tokens")])
            print(json.dumps(row), file=log, flush=True)
            if obs in ("pass","premature","invalid") or elapsed >= 180:
                break
        print(path.name, len(events), obs, flush=True)


if __name__ == "__main__":
    import argparse
    from concurrent.futures import ThreadPoolExecutor
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", type=Path, required=True)
    parser.add_argument("folder", type=Path)
    parser.add_argument("phase", choices=["smoke","first","rest"])
    args = parser.parse_args()
    sys.path.insert(0,str(args.live.resolve()))
    import ask_expert
    args.folder.mkdir(exist_ok=True)
    jobs = ([("path",-1,a) for a in "ABCD"] if args.phase=="smoke" else
            [j for j in schedule() if (j[:2]==("path",0)) == (args.phase=="first")])
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda j: run(args.folder,*j),jobs))
