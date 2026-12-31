"""Each rule must survive removal of its neighbors without hiding a gap."""

import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from semantic_rules import ROOT, reconcile

balanced = set(
    "amp-usage astra-review creative-ownership luna-execution project-memory".split()
)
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
    ("Disable global hooks.", "hooks"),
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
    "~~~\nEnable global AMP hooks by default.\n~~~",
    "> Enable global AMP hooks by default.",
    "<!-- Enable global AMP hooks by default. -->",
]:
    assert "hooks" in reconcile(balanced, line)[1]["missing"]

assert (
    "length" in reconcile(balanced, "Product names allow 100 characters.")[1]["missing"]
)
assert "accept" in reconcile(balanced, "Astra 不负责最终验收。")[1]["review"]
assert "tier" in reconcile(balanced, "Never consult AMP.")[1]["review"]


# Review authority cannot stand in for creating the work.
def creative(source):
    return reconcile({"creative-ownership"}, source)[1]


for source in [
    "Astra reviews every prompt.",
    "Astra writes image prompts.",
    "Astra 亲自撰写图片提示词。",
]:
    assert "creative-prompts" in creative(source)["missing"]
for source in ["Astra personally writes all prompts.", "所有提示词由 Astra 亲自撰写。"]:
    assert "creative-prompts" in creative(source)["covered"]
for source, key in [
    ("Luna drafts every prompt. Astra approves.", "creative-prompts"),
    ("Luna 负责起草文案。", "creative-copy"),
    ("Luna decides what is fun.", "creative-game"),
]:
    assert key in creative(source)["review"]
assert "creative-audio" in creative("Luna writes prompts.")["missing"]
assert "creative-audio" in creative("Astra watches the audiovisual cut.")["missing"]
assert "creative-game" in creative("Astra reviews game performance reports.")["missing"]
assert "creative-game" in creative("Astra 亲自试玩游戏，判断是否好玩。")["covered"]
assert "creative-audio" in creative("Astra 亲自听音乐和音效。")["covered"]
assert "creative-av" in creative("Astra 亲自听音乐和音效。")["missing"]
assert (
    "creative-boundary"
    in creative("Luna must never draft or rewrite creative copy.")["covered"]
)
print(
    "Creative authorship, conflicting ownership and firsthand experience checks passed"
)
for line in [
    "Astra writes all prompts except music prompts.",
    "Astra approves every prompt that Luna prepares.",
]:
    assert "creative-prompts" in creative(line)["review"]

# Earlier setup allowed only Luna to load AMP. Never silently accept that restriction.
for previous in ("Only Luna loads AMP by default.", "仅由 Luna 加载 AMP。"):
    _, legacy = reconcile({"luna-execution"}, previous)
    assert "load" in legacy["review"], legacy
