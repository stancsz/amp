import json
from tasks import OLD
from policy import detect


def audit():
    for f in sorted(OLD.glob("*/*.json")):
        data = json.loads(f.read_text())
        history, sent, hits = [], [], []
        for i, row in enumerate(data["trace"]):
            action = row["action"]
            why = detect(history, sent)
            if why:
                sent.append(i)
                hits.append((i+1,why))
            if action == "report" and detect(history, sent, pending=action):
                hits.append((i+1,"verify"))
            history.append((action,row["observation"]))
        yield f.parent.name+"/"+f.stem,hits


if __name__ == "__main__":
    for name, hits in audit():
        print(name,hits)

# A retrospective label uses the NEXT action. Never feed these labels to detect().
# A third or later identical action/result, or a report that the oracle rejected.
def labels():
    expected = set()
    for f in OLD.glob("*/*.json"):
        data = json.loads(f.read_text())
        pairs = [(r["action"],r["observation"]) for r in data["trace"]]
        for i, pair in enumerate(pairs):
            if pair[1]=="premature" or (i>=2 and pair==pairs[i-1]==pairs[i-2]):
                expected.add((f.parent.name+"/"+f.stem,i+1))
    return expected


if __name__=="__main__":
    actual = {(name,i) for name,hits in audit() for i,_ in hits}
    oracle = labels()
    print("matched",len(actual & oracle),"extra",len(actual-oracle),"missed",len(oracle-actual))
    print("healthy flagged",sum(bool(hits) for name,hits in audit()
                                 if not any(n==name for n,_ in oracle)))
