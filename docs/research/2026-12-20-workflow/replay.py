"""Recompute workflow comparisons from saved outcomes without compiling proposals."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "records"
ORDER = ("solo", "direct", "decompose", "method", "verification", "recovery", "director")
GOOD = {"A","D","J","suite_split","cargo_crlf","unnamed_skip","ordinary"}
BAD = {"B","C","E","F","G","H","I","K","L","missing_second","noise","split_count","suffix","exit","partial"}


def check(value, msg):
    if not value:
        raise ValueError(msg)


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def successes(data):
    if "compile" in data:
        check(data["compile"], "missing compiler failure")
        return set()
    check(data.keys()==GOOD | BAD, "incomplete battery")
    return {k for k, code in data.items() if code == int(k in BAD)}


def passed(arm, stage):
    return successes(read(f"{arm}-{stage}.score"))


def audit(stem):
    data = read(stem+".cross")
    if "compile" in data["base"]:
        return 0, ["build failed"]
    expected = dict(unittest_exact=0, unittest_wrong=1, cargo_exact=0,
                    cargo_wrong=1, ignored=0, FAILED=1)
    check(data["extra"].keys() == expected.keys(), "incomplete supplementary checks")
    misses = [name for name, code in expected.items() if data["extra"][name] != code]
    for owner in ("worker", "lead"):
        proposed = data["proposals"][owner]
        check(proposed["expected"] == 1, "unexpected reviewer control")
        if proposed["actual"] != 1:
            misses.append(owner+"-review")
    return len(successes(data["base"])), misses


def selected(arm):
    if arm == "recovery":
        arm = "solo"
    raw = read(arm+"-verify.json")["text"]
    labels = list(dict.fromkeys(c for c in raw if c in "ABCDEFGHIJKL"))[:3]
    check(len(labels)==3, "missing probe")
    return labels


def main():
    ids = set()
    for record in ROOT.glob("*.json"):
        row = read(record.name)
        arm, stage = record.stem.split("-")
        astra = (arm=="direct" or stage in ("advice","diagnosis") or
                 (arm=="director" and stage=="verify") or
                 (arm=="lead" and stage in ("order","review","gate")))
        check(row["model"]==("gpt-6.3-astra" if astra else "gpt-6-luna"), record.name)
        check(row["dispatches"]==1 and not row["synthetic"] and row["status"]=="completed", record.name)
        check(row["id"] not in ids and row["text"], "duplicate or missing answer")
        ids.add(row["id"])
    print("Distinct real calls",len(ids))
    check(len(ids)==31, "incomplete request evidence")
    for arm in ORDER:
        first = passed(arm,"patch")
        final = first if len(first)==22 else passed(arm,"repair")
        labels = selected(arm)
        if arm in ("verification","recovery"):
            check(first==passed("solo","patch"), "starting patch mismatch")
        initial_misses = sorted((GOOD|BAD)-first)
        print(arm,"first",len(first),"missed",initial_misses,"selected","".join(labels),
              "found",sorted(set(labels)-first),"final",len(final),"hidden",
              sum(len(k)>1 for k in final),"rescued",sorted(final-first),"lost",sorted(first-final))
        check(len(final)<=22,"impossible total")
    for stem in ("solo-patch","direct-patch","method-patch","decompose-patch","director-patch",
                 "lead-patch","solo-repair","method-repair","verification-repair","recovery-repair",
                 "worker-fix","directed-fix"):
        base, misses = audit(stem)
        if "build failed" in misses:
            print(stem,"did not compile, no tests executed")
            continue
        print(stem,"original",base,"/ 22, supplementary",8-len(misses),"/ 8, missed",misses)
    for variant in ("reference","detailed","count","syntax","both","remove-count"):
        base, misses = audit(variant)
        exits = read(variant+".reason")
        check(len(exits)==2 and set(exits)<={0,1}, "invalid real log result")
        print(variant,base+8-len(misses),"/ 30; real ignore reason exits",exits)
    check(read("reference.cross")==read("direct-patch.cross"),"reference drift")
    check(read("detailed.cross")==read("lead-patch.cross"),"lead drift")
    check((ROOT/"solo.feedback").read_bytes()==(ROOT/"recovery.feedback").read_bytes(),
          "different recovery inputs")
    for role in ("lead","worker"):
        print(role,"release decision",read(role+"-gate.json")["text"])


if __name__=="__main__":
    main()
