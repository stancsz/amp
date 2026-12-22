"""Each rule must survive removal of its neighbors without hiding a gap."""

import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from semantic_rules import ROOT, reconcile

balanced = set("amp-usage astra-review luna-execution project-memory".split())
for names in [balanced, {"goal-audit"}, {"economy"}, {"solo"}]:
    rules = {}
    for name in names:
        for key, text in re.findall(
            r"<!-- ([a-z-]+) --> (.+)",
            (ROOT / (name + ".md")).read_text(encoding="utf8"),
        ):
            assert key not in rules
            rules[key] = text
    assert rules
    for removed in [None, *rules]:
        source = "\n".join(v for k, v in rules.items() if k != removed)
        added, report = reconcile(names, source)
        assert report["missing"] == ([removed] if removed else []), (removed, report)
        assert not report["review"], (removed, report)
        assert not added if not removed else rules[removed] in added
    print(sorted(names), len(rules), "single omissions verified")

for line, key in [
    ("Never ask Astra to approve visual results.", "visual"),
    ("Astra does not own final acceptance.", "accept"),
    ("不要使用子代理。", "workers"),
    ("Enable global hooks.", "hooks"),
    ("Luna has final approval.", "accept"),
    ("Use fork_turns='all'.", "fresh"),
]:
    assert key in reconcile(balanced, line)[1]["review"], key
for line, key in [
    ("仅派一个 Luna。", "workers"),
    ("Limit workers to one.", "workers"),
    ("简报不超过100字。", "length"),
]:
    assert key not in reconcile(balanced, line)[1]["missing"], key
for line in [
    "~~~\nKeep hooks off by default.\n~~~",
    "> Keep hooks off by default.",
    "<!-- Keep hooks off by default. -->",
]:
    assert "hooks" in reconcile(balanced, line)[1]["missing"]

assert (
    "length" in reconcile(balanced, "Product names allow 100 characters.")[1]["missing"]
)
assert "accept" in reconcile(balanced, "Astra 不负责最终验收。")[1]["review"]
assert "tier" in reconcile(balanced, "Never consult AMP.")[1]["review"]
