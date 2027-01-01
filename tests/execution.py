"""Offline host replay using the actual CLI journal."""
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

skill = Path("skills/amp").resolve()
sys.path.insert(0, str(skill / "scripts"))
from execution import Journal, release, digest

binary = Path(os.environ.get("AMP_BIN", "target/debug/amp")).resolve()
versions = release(skill)


def reject(fn, reason):
    try:
        fn()
    except ValueError as exc:
        assert reason in str(exc), exc
    else:
        raise AssertionError(reason)


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "task"
    def load(grant="private", expected=versions):
        return Journal(binary, path, "trial", grant, expected)
    reject(lambda: load(expected={}), "release")
    j = load()
    before = j.show()
    j.record(before, "t", "stable", "test", "failed", "v1", exit=1)
    reject(lambda: j.record(before, "t", "stable", "test", "failed", "v1"), "sequence_conflict")
    reject(lambda: load("other"), "original grant")
    assert load().show()["execution"][-1]["evidence"]["exit"] == 1
    assert "private" not in path.read_text()
    with patch("execution.release", return_value={}):
        reject(j.finish, "inconclusive")
    assert j.show()["execution"][-1]["status"] == "invalid"
    print("PASS journal concurrency, resume, original grant, release drift")

from execution import freeze, verify, accepted
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "task"
    root = Path(tmp) / "work"
    root.mkdir()
    p = root / "settings"
    p.write_text('{"global":2,"stage":{},"prod":{}}')
    target = json.loads(p.read_bytes())
    target["stage"]["tries"] = 4
    correct = json.dumps(target).encode()
    j = load()
    assert not accepted(j, root, "missing")
    freeze(j, root, {"settings": correct}, "t", "scope")
    j.record(j.show(), "t", "scope", "worker", "passed", digest({}), claim="passed")
    assert not accepted(j, root, "scope")
    p.write_text('{"global":4,"stage":{},"prod":{}}')
    assert not verify(j, root, "t", "scope", [lambda: 0])
    p.write_bytes(correct)
    assert not verify(j, root, "t", "scope", [lambda: 7, lambda: 0])
    assert not accepted(j, root, "scope")
    assert verify(j, root, "t", "scope", {"stage retry": lambda: 0})
    row = load().show()["execution"][-1]
    assert row["evidence"]["checks"] == ["stage retry"] and row["evidence"]["exits"] == [0]
    assert row["revision"] == row["evidence"]["expected"]
    assert accepted(load(), root, "scope")
    p.write_text("changed")
    assert not accepted(load(), root, "scope")
    assert not verify(j, root, "t", "scope", [lambda: 0])
    p.write_bytes(correct)
    assert not accepted(j, root, "scope")
    assert verify(j, root, "t", "scope", [lambda: 0])
    print("PASS stage only, global edit, masked failure, post-test drift, fresh retest")

from execution import Host

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "task"
    j = load()
    current = dict(session="s", actor="a", turn="t", instructions="i", revision="v",
                   grant=j.grant, stop=False, billing="openai-api")
    calls, effects = [], []
    def advise(binding, policy, args):
        calls.append(binding)
        receipt = "fixture-" + str(len(calls))
        state = j.append(j.show()["seq"]+1, dict(kind="consult_intent", receipt=receipt, final_review=False))
        j.append(state["seq"]+1, dict(kind="consult_result", receipt=receipt, status="completed", synthetic=False))
        return dict(status="completed", synthetic=False, dispatch_count=1, provider="openai-api",
                    served_model="gpt-6.3-astra", receipt_id=receipt, binding=binding,
                    choice="allow", constraints=policy["scope"])

    def run(path, value):
        effects.append(value)
        return ([5, 0] if value<0 else [0, 0]), "redacted\n"*65, "fixture.log"

    base = dict(step="stable", risk="reversible", fields={"path":str, "value":int},
                scope=["local"], dependencies=[], acceptance=["retest", "control"], run=run, check=lambda path,value: 8 if value == 15 else 0)
    ops = {"fix":base, "alias":base, "read":dict(base, risk="read", reproduction=[5,0]),
           "global":dict(base, risk="global", scope=["global"], step="settings"),
           "choice":dict(base, risk="material", step="plan", decision="breakdown")}
    def host(callback=advise):
        return Host(load(), current, lambda:current, ops, callback)
    def action(n, op="fix", **kw):
        return op, dict(path="global" if op=="global" else "local", value=n, **kw)
    def check(status, *args, callback=advise):
        result = host(callback).dispatch(*action(*args))
        assert result["status"] == status, result
        return result

    first = check("error", -1)
    assert first["truncated"] and first["first_error"] == 5 and first["exits"] == [5,0]
    current["turn"] = "next"
    check("hold", -1, "alias")
    check("rejected", "bad")
    check("expected", -3, "read")
    check("error", -2, "alias")
    check("hold", 1, callback=None)
    check("verified", 1)
    assert len(calls) == 1
    check("duplicate", 1)
    check("verified", 2)
    check("hold", 3, "global", callback=None)
    check("verified", 3, "global")
    check("verified", 4, "choice")
    assert len(calls) == 3 and j.show()["consultation"]["remaining"] == 17
    stale = host()
    current["instructions"] = "updated"
    assert stale.dispatch(*action(5))["status"] == "hold"
    check("verified", 5, "choice")
    current["evidence"] = "new"
    check("verified", 6, "choice")
    assert len(calls) == 5
    invalid = lambda *a: dict(advise(*a), served_model="gpt-6.2-sol")
    check("hold", 7, "choice", callback=invalid)
    check("hold", 7, "choice")
    assert len(calls) == 6 and 7 not in effects
    check("hold", 8, "choice", callback=lambda *a: 1/0)
    check("hold", 8, "choice")
    check("verified", 9, "read")
    batch = host().batch([action(10, "read"), action(11, "global", routine=True), action(12)])
    assert [r["status"] for r in batch] == ["verified","rejected","skipped"]
    current["turn"] = "last"
    bad = host().dispatch("global", dict(path="../escape", value=11))
    assert bad["field"] == "path"
    check("hold", 11, "global")
    assert 11 not in effects and 12 not in effects
    assert host().parameters("fix") == {"path":"str", "value":"int"}
    check("error", 15)
    check("verified", 16)
    from verification_loop import journal_report
    report = journal_report(j.show())
    assert report["accepted"] == report["executed"] == report["verified"] + 4, report
    assert report["failures"] == 3 and report["rejected"] == 3 and report["first_action_ms"] >= 0
    assert not any(report[k] for k in ("missed","late","unnecessary","unresolved"))
    print(report)
    state = j.show()
    state["consultation"]["remaining"] = 0
    with patch.object(j, "show", return_value=state):
        assert Host(j, current, lambda:current, ops, advise).dispatch(*action(14,"choice"))["status"] == "hold"
    assert len(calls) == 6
    assert host().batch([None, action(18)]) == [dict(status="rejected",field="action"),dict(status="skipped")]
    for decision in ("method", "recovery", "disputed acceptance"):
        ops["choice"]["decision"] = decision
        check("hold", 18, "choice", callback=None)
        check("verified", 18 + len(calls), "choice")
    ops["choice"]["scope"] = ["local", "other"]
    check("hold", 30, "choice", callback=None)
    check("verified", 30, "choice")
    check("duplicate", 30, "choice")
    assert len(calls) == 10
    ops["audit"] = dict(base, step="audit")
    root = Path(tmp) / "isolated"
    root.mkdir()
    (root / "a").write_bytes(b"old")
    freeze(j, root, {"a": b"new"}, current["turn"], "audit")
    assert not verify(j, root, current["turn"], "audit", [lambda: 1])
    check("verified", 41, "audit", callback=None)
    current["turn"] = "retest"
    assert not verify(load(), root, current["turn"], "audit", [lambda: 1])
    blocked = host(None).dispatch(*action(42, "audit"))["status"]
    (root / "a").write_bytes(b"new")
    assert verify(load(), root, current["turn"], "audit", [lambda: 0])
    check("verified", 43, "audit", callback=None)

    ops["input"] = dict(base, step="input")
    ops["inspect"] = dict(base, risk="read", step="input")
    first_bad = host().dispatch(*action(44, "input", extra=1))
    current["turn"] = "retry"
    changed = host().dispatch(*action(45, "input"))
    stopped = host().dispatch(*action(44, "input"))
    reads = [host().dispatch(*action(46, "inspect", extra=1))["status"] for _ in range(3)]
    observed = blocked, first_bad["field"], changed["status"], stopped["status"], reads
    assert observed == ("hold", "extra", "rejected", "hold", ["rejected", "rejected", "hold"]), observed
    assert not set(effects).intersection([42, 44, 45, 46])
    ops["correct"] = dict(base, step="correct")
    assert host().dispatch(*action(47, "correct", extra=1))["field"] == "extra"
    check("verified", 47, "correct")
    print("PASS independent recovery, targeted corrections and bounded reads")
    current["stop"] = True
    check("hold", 13)
    print("PASS four risks, stop, rename, batch, rejection, recovery, duplicate, invalid and unavailable advisor")

from execution import scoped_lesson

lesson = dict(scope="config", support=["a","b"], counterexample="c",
              control_passed=True, approved=True, text="check stage")
assert scoped_lesson("config", lesson) == "check stage"
assert not scoped_lesson("data", lesson)
for change in (dict(support=["a","a"]),dict(counterexample="a"),dict(approved=False),dict(control_passed=False)):
    assert not scoped_lesson("config", dict(lesson, **change))
print("PASS scoped lesson review and held-out control")

# Replay all archived attempts as observations. Missing original events stay unknown.
import csv
archive = Path("docs/archive/2026-12-31-luna-delivery/recheck/results.csv")
with tempfile.TemporaryDirectory() as tmp, archive.open() as source:
    path = Path(tmp) / "task"
    j = load()
    state = j.show()
    for row in csv.DictReader(source):
        state = j.record(state, "archive", row["run"], "import", "observed", row["guide_sha256"],
                         source=archive.as_posix(), metrics=row)
    attempts = {r["step"]:r["evidence"]["metrics"] for r in load().show()["execution"]
                if r["operation"] == "import"}
    assert len(attempts) == 14
    for names in (("abo","cbo","jbo"), ("aen","cen","jen")):
        totals = {k:sum(int(attempts[n][k]) for n in names)
                  for k in ("passed","checks","total","uncached_input","actions")}
        totals["wall_s"] = round(sum(float(attempts[n]["wall_s"]) for n in names), 3)
        assert totals["passed"] == totals["checks"] == 30
        print(names, totals, "cost unknown")
