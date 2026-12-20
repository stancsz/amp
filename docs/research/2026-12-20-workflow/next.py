"""Generate a counterbalanced decision-ownership experiment. Offline, no dispatches."""
import json
from collections import Counter

STAGES = ("decomposition", "method", "implementation", "test_design", "diagnosis", "release")
# Leave each judgment with Luna in turn to isolate its value in the full workflow.
CANDIDATES = tuple(s for s in STAGES if s != "implementation")
ARMS = ("solo", "direct", "directed") + tuple("without_"+s for s in CANDIDATES)


def owners(arm):
    if arm not in ARMS:
        raise ValueError(arm)
    return {s: "Luna" if arm == "solo" or arm == "without_"+s or
            (s == "implementation" and arm != "direct") else "Astra" for s in STAGES}


def schedule():
    rows = []
    for i in range(len(ARMS)):
        order = ARMS[i:]+ARMS[:i]
        for position, arm in enumerate(order):
            rows.append(dict(task_slot=i+1, position=position+1, arm=arm, owners=owners(arm)))
    return rows


def validate(rows):
    for attr in ("task_slot", "position"):
        for i in range(1, len(ARMS)+1):
            if Counter(r["arm"] for r in rows if r[attr]==i) != Counter(ARMS):
                raise ValueError("unbalanced "+attr)
    for row in rows:
        if row["arm"].startswith("without_"):
            changed = [s for s in STAGES if row["owners"][s] != owners("directed")[s]]
            if changed != [row["arm"].removeprefix("without_")]:
                raise ValueError("multiple decisions changed")


if __name__=="__main__":
    matrix = schedule()
    validate(matrix)
    print(json.dumps(matrix,indent=2))
