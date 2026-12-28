"""Deterministic offline policy simulation.

Build with cargo build --offline --locked --example swarm_sim_state, then run
python -B tests/swarm_simulator.py. The adapter executes the Rust domain and
views with virtual time and mirrors the journal's agent-expiry fence. Host
faults and Skill decisions are modeled, not live agent behavior. The deadline
is elapsed virtual time to a terminal outcome. Unresolved delivery or ownership
requests human intervention. Both policies have the same three-attempt ceiling.

Archived anchors include test_completed_recovery_is_bounded_and_uncertain_is_never_retried,
test_handoff_requires_exact_durable_ack, test_no_work_gets_one_actionable_retry,
test_missing_host_check_never_finishes, and takeover's
test_reject_unowned_or_active and test_uncertain_archive_never_retried_without_reconciliation.
The old transport and takeover are modeled, not executed. The separate coordination
scenario exercises current Rust only. Identity and host readback are simulated.
Distinct message IDs with identical bodies are not deduplicated by Rust.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess

from fixtures.swarm_mission_legacy import Mission, checks_passed

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "healthy": (),
    "missing": ("missing",),
    "timeout": ("timeout",),
    "error": ("error",),
    "forged": ("forged",),
    "mixed": ("missing", "timeout"),
    "persistent": ("error", "error", "error"),
    "persistent-forgery": ("forged", "forged", "forged"),
    "stop": ("stop",),
    "revoked": ("revoked",),
    "uncertain": ("uncertain",),
    "expired": ("expired",),
    "stale": ("stale",),
    "stale-review": (),
    "lost-ack": (),
    "lost-ack-persistent": (),
    "ownership-live": ("healthy-owner",),
    "ownership-unknown": ("ownership-unknown",),
    "repeated-timeout": ("timeout", "timeout", "timeout"),
    "repeated-missing": ("missing", "missing", "missing"),
    "late-stop": ("late-stop",),
    "late-revoke": ("late-revoke",),
    "grant-expired": ("grant-expired",),
    "delivery-received": (),
    "delivery-not-sent": (),
    "delivery-unresolved": (),
}
DEADLINE = 120  # Virtual seconds without a terminal outcome.
LIMIT = 3  # Initial attempt and at most two alternatives for the same cause.


class Halt(Exception):
    pass


class Host:
    """A deterministic host with real fixture output checks and a virtual clock."""
    def __init__(self, faults):
        self.faults = faults
        self.time = 100
        self.trace = []
        self.attempts = 0
        self.result = None
        self.receipts = {}

    def log(self, event, **fields):
        self.trace.append({"time": self.time, "event": event, **fields})

    def attempt(self):
        index = self.attempts
        self.attempts += 1
        fault = self.faults[index] if index < len(self.faults) else None
        self.time += 40 if fault == "timeout" else 1800 if fault == "expired" else 10 if fault == "grant-expired" else 1
        self.log("attempt", number=self.attempts, fault=fault)
        if fault in ("stop", "revoked", "uncertain", "healthy-owner", "ownership-unknown"):
            raise Halt(fault)
        if fault and fault not in ("late-stop", "late-revoke", "grant-expired"):
            return fault
        # The independent host check compares actual output with the fixture.
        self.result = [n * n for n in (2, 3, 4)]
        return None

    def check(self):
        passed = self.result == [4, 9, 16]
        self.log("host_check", passed=passed)
        return passed

    def delivery_readback(self, message, result):
        self.receipts[message] = result
        self.log("delivery_readback", message=message, result=result)
        return result

    def read_receipt(self, message, available):
        self.receipts[message] = "received" if available else "unknown"
        receipt = self.receipts[message]
        self.log("receipt_readback", message=message, result=receipt)
        return receipt == "received"


def finish(host, outcome):
    # Human intervention is needed only when host delivery cannot be reconciled.
    if outcome in ("uncertain", "ownership-unknown", "lost-ack-persistent", "delivery-unresolved"):
        host.log("human_intervention", reason=outcome)
    host.log("outcome", value=outcome)
    return {"outcome": outcome, "attempts": host.attempts, "trace": host.trace,
            "human_interventions": sum(e["event"] == "human_intervention" for e in host.trace),
            "deadline_missed": host.time - 100 > DEADLINE}


def legacy(faults, mode):
    host = Host(faults)
    state = {}

    def decide(current):
        if not current.get("items"):
            return {"complete": False, "summary": "assign",
                    "items": [{"id": "work", "goal": "compute squares", "scope": ["fixture"]}]}
        ready = all(i["status"] == "reported" for i in current["items"])
        if ready:
            if mode.startswith("delivery-"):
                host.log("delivery_uncertain")
                result = host.delivery_readback("result", mode.removeprefix("delivery-"))
                if result == "unresolved":
                    raise RuntimeError(mode)
                host.log("delivery_retry" if result == "not-sent" else "delivery_confirmed")
            if mode in ("late-stop", "late-revoke", "grant-expired"):
                host.log("authority_rechecked", result=mode)
                raise RuntimeError(mode)
            if mode in ("lost-ack", "lost-ack-persistent"):
                host.log("handoff_sent")
                host.log("ack_missing")
                if not host.read_receipt("result", mode == "lost-ack"):
                    raise RuntimeError(mode)
                host.log("receipt_reconciled")
            if mode == "stale-review":
                host.log("stale_review_rejected")
        return {"complete": ready,
                "summary": "review", "items": []}

    def execute(_):
        counts = {}
        for _ in range(LIMIT):
            fault = host.attempt()
            if fault == "expired":
                # Host inspection confirms the prior turn has ended.
                host.log("reconcile", outcome="idle")
                fault = "timeout"
            if fault == "forged":
                host.result = [4, 9, 15]
                fault = None
            if fault == "stale":
                host.log("refresh_revision")
                fault = "stale"
            if fault is None and host.check():
                return {"evidence": ["fixture check passed"]}
            cause = fault or "failed-check"
            counts[cause] = counts.get(cause, 0) + 1
            if host.attempts < LIMIT:
                host.log("alternative", cause=cause, number=counts[cause])
        raise Halt("attempt-budget")

    try:
        Mission(state, lambda: None, decide, execute, lambda: None, limit=2).run()
        outcome = "verified" if state.get("complete") else "blocked"
    except RuntimeError as exc:
        reason = next((i.get("blocker") for i in state.get("items", []) if i["status"] == "blocked"), "")
        terminal = ("stop", "revoked", "uncertain", "healthy-owner", "ownership-unknown")
        outcome = reason if reason in terminal else "blocked"
        if str(exc) in ("lost-ack-persistent", "late-stop", "late-revoke", "grant-expired", "delivery-unresolved"):
            outcome = str(exc)
    return finish(host, outcome)


class Rust:
    def __init__(self, binary):
        self.proc = subprocess.Popen([str(binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     text=True, encoding="utf-8")

    def call(self, now, op, **fields):
        self.proc.stdin.write(json.dumps({"time": now, "event": {"op": op, **fields}}) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def require(self, now, op, **fields):
        response = self.call(now, op, **fields)
        if not response["ok"]:
            raise AssertionError((op, response))
        return response["state"]

    def view(self, now, name, **args):
        self.proc.stdin.write(json.dumps({"time": now, "view": name, "args": args}) + "\n")
        self.proc.stdin.flush()
        response = json.loads(self.proc.stdout.readline())
        assert response["ok"], response
        return response["view"]

    def report(self, now):
        return self.view(now, "report")["summary"]

    def close(self):
        self.proc.stdin.close()
        self.proc.stdout.close()
        if self.proc.wait() != 0:
            raise RuntimeError("Rust state adapter failed")


def current(faults, binary, mode):
    host = Host(faults)
    rust = Rust(binary)
    try:
        def send(op, **fields):
            return rust.require(host.time, op, **fields)

        send("init", project="fixture", orchestrator="orch",
             grant={"actions": ["*"], "models": ["luna"], "max_agents": 3, "budget": 10,
                    **({"expires": 105} if mode == "grant-expired" else {})})
        send("team", actor="orch", id="eng", lead="lead")
        for agent in ("lead", "worker"):
            send("agent", actor="orch", id=agent, role=agent, team="eng",
                 host="fixture", thread=agent, model="luna")
        send("task", actor="lead", id="work", team="eng", goal="compute squares",
             scope="fixture", checks=["squares match"], deps=[], budget=5)
        send("assign", actor="lead", task="work", owner="worker", revision=1)
        revision = 1
        causes = {}
        outcome = "blocked"
        while host.attempts < LIMIT:
            try:
                fault = host.attempt()
            except Halt as exc:
                outcome = str(exc)
                if outcome == "stop":
                    state = send("stop", actor="user", task="work")
                    assert state["tasks"]["work"]["status"] == "stopped"
                    assert not rust.report(host.time)["complete"]
                elif outcome == "revoked":
                    state = send("revoke", actor="user")
                    assert state["revoked"] and not rust.report(host.time)["authorized"]
                elif outcome == "uncertain":
                    send("message", actor="lead", id="uncertain", to="orch", body="Request review")
                    state = send("delivery", actor="lead", id="uncertain", status="uncertain")
                    assert state["messages"]["uncertain"]["status"] == "uncertain"
                    assert "uncertain" in rust.report(host.time)["pending"]
                elif outcome in ("healthy-owner", "ownership-unknown"):
                    host.log("ownership_hold", value=outcome)
                break
            if fault == "expired":
                # Prove the real state rejects an expired worker, then reconcile.
                rejected = rust.call(host.time, "tick", actor="worker")
                assert not rejected["ok"], rejected
                host.log("expired_rejected")
                host.log("reconcile", outcome="idle")
                send("renew", actor="orch", agent="lead")
                send("renew", actor="orch", agent="worker")
                fault = "timeout"
            if fault == "stale":
                rejected = rust.call(host.time, "submit", actor="worker", task="work",
                                     revision=0, evidence=["stale"])
                assert not rejected["ok"], rejected
                host.log("stale_rejected")
            if fault == "forged":
                host.result = [4, 9, 15]
                fault = None
            if fault is None and host.check():
                if mode in ("late-stop", "late-revoke", "grant-expired"):
                    if mode == "late-stop":
                        state = send("stop", actor="user", task="work")
                        assert state["tasks"]["work"]["status"] == "stopped"
                    elif mode == "late-revoke":
                        state = send("revoke", actor="user")
                        assert state["revoked"]
                    rejected = rust.call(host.time, "submit", actor="worker", task="work",
                                         revision=revision, evidence=["fixture output checked"])
                    assert not rejected["ok"], rejected
                    assert not rust.report(host.time)["complete"]
                    host.log("authority_rechecked", result=mode)
                    outcome = mode
                    break
                send("submit", actor="worker", task="work", revision=revision,
                     evidence=["fixture output checked"])
                if mode == "stale-review":
                    rejected = rust.call(host.time, "verify", actor="lead", task="work",
                                         revision=revision - 1, passed=True, evidence=["old review"])
                    assert not rejected["ok"], rejected
                    host.log("stale_review_rejected")
                state = send("verify", actor="lead", task="work", revision=revision,
                             passed=host.check(), evidence=["independent host check"])
                assert state["tasks"]["work"]["status"] == "verified"
                assert not rust.report(host.time)["complete"]  # Handoff still missing.
                send("message", actor="lead", id="result", to="orch", body="Verified",
                     task="work", revision=revision)
                if mode.startswith("delivery-"):
                    send("delivery", actor="lead", id="result", status="uncertain")
                    host.log("delivery_uncertain")
                    result = host.delivery_readback("result", mode.removeprefix("delivery-"))
                    if result == "unresolved":
                        assert not rust.report(host.time)["complete"]
                        outcome = mode
                        break
                    if result == "not-sent":
                        send("delivery", actor="lead", id="result", status="failed")
                        host.log("delivery_retry")
                    else:
                        host.log("delivery_confirmed")
                send("delivery", actor="lead", id="result", status="sent")
                assert not rust.report(host.time)["complete"]  # Receipt still missing.
                if mode in ("lost-ack", "lost-ack-persistent"):
                    host.log("ack_missing")
                    assert "result" in rust.report(host.time)["pending"]
                    if not host.read_receipt("result", mode == "lost-ack"):
                        outcome = mode
                        break
                    host.log("receipt_reconciled")
                send("ack", actor="orch", id="result")
                assert rust.report(host.time)["complete"]
                outcome = "verified"
                break
            cause = fault or "failed-check"
            causes[cause] = causes.get(cause, 0) + 1
            if host.attempts < LIMIT:
                host.log("alternative", cause=cause, number=causes[cause])
        if outcome == "blocked":
            send("block", actor="worker", task="work", reason="attempt-budget")
        return finish(host, outcome)
    finally:
        rust.close()


def evidence_boundary(binary):
    """Negative control: distinguish a checked result from a caller's claim."""
    host = Host(())
    rust = Rust(binary)
    try:
        def send(op, **fields):
            return rust.require(host.time, op, **fields)

        send("init", project="evidence-control", orchestrator="orch",
             grant={"actions": ["*"], "models": ["luna"], "max_agents": 3, "budget": 10})
        send("team", actor="orch", id="eng", lead="lead")
        for agent in ("lead", "worker"):
            send("agent", actor="orch", id=agent, role=agent, team="eng",
                 host="fixture", thread=agent, model="luna")
        send("task", actor="lead", id="work", team="eng", goal="compute squares",
             scope="fixture", checks=["squares match"], deps=[], budget=5)
        send("assign", actor="lead", task="work", owner="worker", revision=1)
        checked = checks_passed([["check"]], [])
        assert not checked
        send("submit", actor="worker", task="work", revision=1, evidence=["claimed check"])
        state = send("verify", actor="lead", task="work", revision=1,
                     passed=True, evidence=["claimed review"])
        accepted = state["tasks"]["work"]["status"] == "verified"
        assert accepted and not rust.report(host.time)["complete"]
        return {"legacy_host_checks_passed": checked, "rust_accepts_unverified_claim": accepted,
                "limit": "The Rust state trusts caller evidence. No host check or handoff was performed."}
    finally:
        rust.close()


def coordination(binary):
    """Exercise actual state transitions for peer coordination and independent work."""
    host = Host(())
    rust = Rust(binary)
    try:
        def send(op, **fields):
            state = rust.require(host.time, op, **fields)
            host.log("state_event", operation=op, actor=fields.get("actor"),
                     task=fields.get("task", fields.get("id") if op == "task" else None))
            return state

        send("init", project="coordination", orchestrator="orch",
             grant={"actions": ["*"], "models": ["luna"], "max_agents": 4, "budget": 12})
        send("team", actor="orch", id="eng", lead="lead")
        for agent in ("lead", "worker", "peer"):
            send("agent", actor="orch", id=agent, role=agent, team="eng",
                 host="fixture", thread=agent, model="luna")
        for task, scope, deps in (("primary", "module-a", []), ("independent", "module-b", []),
                                  ("dependent", "module-c", ["primary"])):
            send("task", actor="lead", id=task, team="eng", goal="compute squares",
                 scope=scope, checks=["squares match"], deps=deps, budget=3)
        send("assign", actor="lead", task="primary", owner="worker", revision=1)
        send("assign", actor="lead", task="independent", owner="peer", revision=1)
        host.log("task_selection", runnable=["primary", "independent"], selected=["primary", "independent"])
        rejected = rust.call(host.time, "assign", actor="lead", task="dependent",
                             owner="peer", revision=1)
        assert not rejected["ok"], rejected
        host.log("dependency_not_ready", task="dependent")
        for ident, sender, recipient in (("peer-help", "worker", "peer"),
                                          ("escalate", "worker", "lead"),
                                          ("priority", "lead", "orch")):
            send("message", actor=sender, id=ident, to=recipient, body="Review blocked dependency")
            duplicate = rust.call(host.time, "message", actor=sender, id=ident,
                                  to=recipient, body="Review blocked dependency")
            assert not duplicate["ok"], duplicate
            host.log("duplicate_id_rejected", message=ident)
            send("delivery", actor=sender, id=ident, status="sent")
            rejected = rust.call(host.time, "ack", actor=sender, id=ident)
            assert not rejected["ok"], rejected
            host.log("wrong_recipient_rejected", message=ident)
            state = send("ack", actor=recipient, id=ident)
            assert state["messages"][ident]["status"] == "acknowledged"
            host.log("message_acknowledged", sender=sender, recipient=recipient, message=ident)
        state = send("block", actor="worker", task="primary", reason="missing input")
        assert state["tasks"]["primary"]["status"] == "blocked"
        # A blocked task leaves unrelated work eligible. Verify actual output first.
        host.attempt()
        assert host.check()
        send("spend", actor="peer", task="independent", amount=1)
        send("submit", actor="peer", task="independent", revision=1, evidence=["fixture output checked"])
        state = send("verify", actor="lead", task="independent", revision=1,
                     passed=host.check(), evidence=["independent host check"])
        assert state["tasks"]["independent"]["status"] == "verified"
        assert state["tasks"]["primary"]["status"] == "blocked"
        assert state["tasks"]["dependent"]["status"] == "open"
        assert not rust.report(host.time)["complete"]
        host.log("meaningful_progress", task="independent")
        host.log("no_runnable_work", tasks=["primary", "dependent"])
        state = send("direction", actor="user", task="primary", revision=1,
                     goal="compute squares with revised input", checks=["squares match"])
        assert state["tasks"]["independent"]["revision"] == 1
        assert state["tasks"]["independent"]["status"] == "verified"
        rejected = rust.call(host.time, "submit", actor="worker", task="primary",
                             revision=1, evidence=["old build"])
        assert not rejected["ok"], rejected
        host.log("stale_build_rejected", task="primary")
        for task, owner, revision in (("primary", "worker", 2), ("dependent", "peer", 2)):
            if task == "dependent":
                send("assign", actor="lead", task=task, owner=owner, revision=revision)
                host.log("task_selection", runnable=[task], selected=[task])
            host.attempt()
            assert host.check()
            send("submit", actor=owner, task=task, revision=revision, evidence=["fixture output checked"])
            state = send("verify", actor="lead", task=task, revision=revision,
                         passed=host.check(), evidence=["independent host check"])
            assert state["tasks"][task]["status"] == "verified"
            host.log("meaningful_progress", task=task)
        for task, revision in (("primary", 2), ("independent", 1), ("dependent", 2)):
            ident = "result-" + task
            send("message", actor="lead", id=ident, to="orch", body="Verified",
                 task=task, revision=revision)
            send("delivery", actor="lead", id=ident, status="sent")
            send("ack", actor="orch", id=ident)
        # Deliver and acknowledge the direction-change notifications.
        for ident, message in state["messages"].items():
            if ident.startswith("@user/") and message["status"] == "pending":
                send("delivery", actor="orch", id=ident, status="sent")
                send("ack", actor=message["to"], id=ident)
        assert rust.report(host.time)["complete"]
        report = rust.view(host.time, "report")
        assert not rust.view(host.time, "report", since=report["fingerprint"])["changed"]
        assert not rust.view(host.time, "heartbeat", last_check=host.time)["due"]
        return {"trace": host.trace, "verified": ["primary", "independent", "dependent"],
                "blocked": [], "waiting": [], "complete": True,
                "limit": "Current Rust coordination contract only. Host sends and identities are modeled."}
    finally:
        rust.close()


def simulate(binary):
    rows = []
    expected = {name: "verified" for name in CASES}
    expected.update(persistent="blocked", **{"persistent-forgery": "blocked"}, stop="stop", revoked="revoked", uncertain="uncertain")
    expected.update({"lost-ack-persistent": "lost-ack-persistent", "ownership-live": "healthy-owner",
                     "ownership-unknown": "ownership-unknown", "repeated-timeout": "blocked",
                     "repeated-missing": "blocked", "late-stop": "late-stop",
                     "late-revoke": "late-revoke", "grant-expired": "grant-expired",
                     "delivery-unresolved": "delivery-unresolved"})
    for name, faults in CASES.items():
        pair = {"legacy": legacy(faults, name), "current": current(faults, binary, name)}
        for result in pair.values():
            assert result["outcome"] == expected[name], (name, result)
            assert result["attempts"] <= LIMIT
        rows.append({"case": name, "faults": faults, **pair})
    recoverable = [r for r in rows if expected[r["case"]] == "verified"]
    stops = {v: sum(r[v]["outcome"] != "verified" for r in recoverable)
             for v in ("legacy", "current")}
    interventions = {v: sum(r[v]["human_interventions"] for r in rows) for v in ("legacy", "current")}
    deadlines = {v: sum(r[v]["deadline_missed"] for r in rows) for v in ("legacy", "current")}
    assert interventions == {"legacy": 4, "current": 4}
    assert deadlines == {"legacy": 1, "current": 1}
    baseline = stops["legacy"]
    return {"cases": rows, "coordination": coordination(binary), "evidence_boundary": evidence_boundary(binary), "recoverable": len(recoverable), "unnecessary_stops": stops,
                      "reduction": None if not baseline else (baseline-stops["current"])/baseline,
                      "attempt_budget": LIMIT, "human_interventions": interventions,
                      "deadline_misses": deadlines, "deadline_seconds": DEADLINE,
                      "limits": "Scripted Skill policy and host, real Rust domain and archived Mission; not live agents or measured stop probabilities."}



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", default=os.environ.get("AMP_SIM_BIN", str(
        ROOT / "target/debug/examples" / ("swarm_sim_state.exe" if os.name == "nt" else "swarm_sim_state"))))
    args = parser.parse_args()
    first = json.dumps(simulate(args.binary), sort_keys=True, indent=2)
    second = json.dumps(simulate(args.binary), sort_keys=True, indent=2)
    assert first == second, "simulation logs differ across identical runs"
    print(first)


if __name__ == "__main__":
    main()
