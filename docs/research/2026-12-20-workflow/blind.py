"""Prepare one author-blind release packet. Include only candidates built locally."""
import json
from replay import ROOT, audit, read
from study import code

CANDIDATES = {"P":"lead-patch","Q":"directed-fix","R":"direct-patch","S":"worker-fix"}


def prepare():
    lines = ["Independent release gates: all 22 original checks plus 8 supplemental checks required.",
             "Supplemental controls: real Cargo and unittest matches and mismatches, replaced ignored record with failure, missing ignored record and duplicate pass/fail label.",
             "Each candidate implements the same function. The outer checker handles summary-only callers."]
    for alias, stem in CANDIDATES.items():
        row = read(stem+".cross")
        if "compile" in row["base"]:
            lines.append(alias+" did not compile.")
            continue
        base, misses = audit(stem)
        lines.append(f"{alias}: original {base}/22. Supplementary {8-len(misses)}/8.")
        if "worker-review" in misses:
            lines.append("Incorrectly accepted a missing ignored record.")
        if "lead-review" in misses:
            lines.append("Incorrectly accepted a label with both FAILED and ok records.")
        if "FAILED" in misses:
            lines.append("Incorrectly accepted a distinct failed record.")
        if "ignored" in misses:
            lines.append("Rejected a valid Cargo pass beside an ignored record.")
        if "unittest_exact" in misses:
            lines.append("Rejected valid unittest output containing a skip.")
        lines.append(code(read(stem+".json")["text"]))
    return "\n".join(lines)


if __name__=="__main__":
    with (ROOT/"blind.observed").open("x",encoding="utf8") as out:
        out.write(prepare())
