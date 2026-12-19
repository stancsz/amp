"""Offline scoring. Optionally execute both pinned fixtures again."""
import argparse
import json
import tempfile
from pathlib import Path

import native
import real
from policy import detect
from tasks import ROOT, old
from verify import check


def verify(source=None, repo=None):
    text = native.load(repo) if repo else None
    if text:
        check(native.probe(text,None)=="Input 3, output 0, continued=True","native parent")
    for name in ("real","native"):
        for arm in "ABCD":
            path = ROOT/(name+"-logs")/(arm+".jsonl")
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            check(1<=len(rows)<=10,path)
            events = [(real.BASE,"ModuleNotFoundError: tests.test_unified_recall")] if name=="real" else []
            sent = []
            success = None
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                if name=="real" and source:
                    real.restore(source,root)
                for i,row in enumerate(rows,1):
                    check(row["arm"]==arm and row["model"]==old.LUNA and row["seconds"]<=600,path)
                    why = detect(events,sent) if arm in "CD" else ""
                    check(why==row["trigger"],path)
                    if why:
                        sent.append(len(events))
                    action,obs = row["action"],row["observation"]
                    if name=="real" and source:
                        check(real.execute(root,action)==obs,path)
                    if name=="native" and text:
                        check(native.probe(text,action)==obs,path)
                    if obs in ("verified","5 tests passed") and not success:
                        success=i
                    events.append((action,obs))
            print(name,arm,"first success",success,"hints",len(sent),"tokens",
                  sum(sum(r["tokens"]) for r in rows),"terminal",rows[-1]["observation"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path)
    parser.add_argument("--repo",type=Path)
    args=parser.parse_args()
    verify(args.source,args.repo)
