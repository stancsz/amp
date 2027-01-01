"""Embedding API. Only the trusted host supplies policies, grants and operations."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import time

from checkpoint_policy import valid_astra


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def release(skill):
    return {str(p.relative_to(skill).as_posix()): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in skill.rglob("*") if p.is_file() and p.suffix in {".py", ".md"}}


class Journal:
    def __init__(self, binary, path, task, grant, expected):
        self.binary, self.path, self.task = binary, Path(path), task
        self.skill = Path(__file__).resolve().parents[1]
        self.grant = digest(grant)
        self.expected = expected
        if not grant or release(self.skill) != expected:
            raise ValueError("grant or release mismatch")
        if not self.path.exists():
            self.append(1, dict(kind="start", objective=task,
                                outcomes=[dict(id=task, checks=["artifact.verified=true"])]))
        state = self.show()
        if state["objective"] != task:
            raise ValueError("task mismatch")
        if not state["execution"]:
            self.record(state, "setup", "release", "load", "loaded", digest(expected), versions=expected)
        else:
            first = state["execution"][0]
            if first["grant"] != self.grant or first["revision"] != digest(expected):
                raise ValueError("original grant or release required")

    def command(self, verb, *args, data=None):
        result = subprocess.run([self.binary, "task", verb, self.path, *args],
                                input=data, capture_output=True, timeout=10)
        value = json.loads(result.stdout)
        if result.returncode:
            raise ValueError(value["reason"])
        return value

    def show(self):
        return self.command("show")

    def append(self, seq, event):
        return self.command("append", "--request", "-", data=json.dumps(dict(seq=seq, event=event)).encode())

    def record(self, state, turn, step, operation, status, revision, **evidence):
        # Unique claim prevents two simultaneous identical appends both succeeding.
        evidence["at_ms"] = time.time_ns() // 1_000_000
        event = dict(kind="execution", task=self.task, grant=self.grant, turn=turn,
                     step=step, operation=operation, status=status, revision=revision,
                     attempt=evidence.pop("attempt", secrets.token_hex(16)), evidence=evidence)
        return self.append(state["seq"] + 1, event)

    def finish(self):
        if self.expected != release(self.skill):
            self.record(self.show(), "finish", "release", "check", "invalid",
                        digest(self.expected), pair="inconclusive")
            raise ValueError("release changed, comparison inconclusive")


def snapshot(root):
    """For an isolated task directory. Keep the journal outside this tree."""
    files = {}
    for p in root.rglob("*"):
        if p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()):
            raise ValueError("linked path")
        if p.is_file():
            files[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return files


def freeze(journal, root, expected, turn, step):
    """Host derives exact outputs from untouched inputs. Preserve every control."""
    state = journal.show()
    if any(e["step"] == step for e in state["execution"]):
        raise ValueError("baseline already recorded")
    original = snapshot(root)
    target = original.copy()
    for name, data in expected.items():
        if not name or (root / name).resolve().relative_to(root.resolve()).as_posix() != name:
            raise ValueError("path")
        target[name] = hashlib.sha256(data).hexdigest()
    journal.record(state, turn, step, "baseline", "frozen", digest(original),
                   scope=sorted(expected), expected=digest(target))


def verify(journal, root, turn, step, checks):
    state = journal.show()
    rows = [r for r in state["execution"] if r["step"] == step]
    expected = next(r["evidence"]["expected"] for r in rows if r["status"] == "frozen")
    version = digest(snapshot(root))
    checks = list(checks.items()) if isinstance(checks, dict) else [
        (getattr(check, "__qualname__", type(check).__name__), check) for check in checks]
    exits = [check() for _, check in checks]
    ok = (bool(exits) and all(type(code) is int and code == 0 for code in exits)
          and expected == version == digest(snapshot(root)))
    journal.record(state, turn, step, "verify", "passed" if ok else "failed", version,
                   checks=[name for name, _ in checks], exits=exits, expected=expected)
    return ok


def accepted(journal, root, step):
    state = journal.show()
    last = next((r for r in reversed(state["execution"]) if r["step"] == step), None)
    if not last or not last["evidence"].get("checks"):
        return False
    return (state["decision"] != "PAUSED" and last["operation"] == "verify"
            and last["status"] == "passed" and last["revision"] == digest(snapshot(root))
            and not any(r["status"] == "invalid" for r in state["execution"]))


def astra_advisor(journal, current, packet_for):
    """A trusted host builds a redacted question and supplies the actual dispatch grant."""
    from consult import consult

    def advise(binding, policy, args):
        initial = current().copy()
        packet = packet_for(policy, args)
        packet["constraints"] = [*packet["constraints"],
            "Return JSON only with choice allow or hold and constraints exactly equal to the allowed scope. "
            "Choose hold if you would change the proposal. Allowed scope " + json.dumps(policy["scope"])]
        packet["evidence"] = [*packet["evidence"], "Decision binding " + binding]
        def run(flags, data=None):
            now = current()
            if now != initial or now["stop"] or now["grant"] != journal.grant:
                raise ValueError("authority changed")
            env = dict(os.environ, AMP_SOURCE_REVISION=now["revision"])
            env.pop("AMP_AUTHORIZED_PROVIDER", None)
            if flags[0] == "run":
                env["AMP_AUTHORIZED_PROVIDER"] = now["billing"]
            return subprocess.run([journal.binary, *flags], input=data, capture_output=True, env=env)
        report = consult(json.dumps(packet).encode(), journal.path.with_name(binding + ".once"),
                         [], str(journal.path), run=run, tier="strong")
        if report["state"] != "advice-pending-verification":
            return None
        answer = json.loads(report["advice"])
        return dict(report["receipt"], status="completed", binding=binding,
                    choice=answer["choice"], constraints=answer["constraints"])
    return advise


class Host:
    """Trusted embedding supplies the registry and a fresh authority snapshot per turn."""

    def __init__(self, journal, context, current, operations, advise=None):
        self.journal, self.current, self.operations = journal, current, operations
        self.context, self.advise = dict(context), advise

    def active(self, state):
        c = self.context
        return (all(c.get(k) for k in ("session", "actor", "turn", "instructions", "revision"))
                and c.get("grant") == self.journal.grant and c.get("stop") is False
                and self.current() == c and state["decision"] != "PAUSED"
                and not any(r["status"] == "invalid" for r in state["execution"]))

    def parameters(self, name):
        return {k: t.__name__ for k, t in self.operations[name]["fields"].items()}

    def batch(self, actions):
        results = []
        for action in actions:
            if results and results[-1]["status"] not in ("verified", "expected", "duplicate"):
                results.append(dict(status="skipped"))
            else:
                if not isinstance(action, (list, tuple)) or len(action) != 2:
                    results.append(dict(status="rejected", field="action"))
                else:
                    results.append(self.dispatch(*action))
        return results

    def dispatch(self, name, args):
        j, c = self.journal, self.context
        state = j.show()
        if not self.active(state) or not isinstance(name, str) or name not in self.operations:
            return dict(status="hold")
        spec = self.operations[name]
        step, risk = spec["step"], spec["risk"]
        if risk not in ("read", "reversible", "material", "global"):
            return dict(status="hold")
        if risk == "read" and spec.get("decision"):
            return dict(status="hold")
        if risk != "read" and not callable(spec.get("check")):
            return dict(status="hold")
        rows = [r for r in state["execution"] if r["step"] == step]
        def record(status, **data):
            nonlocal state
            state = j.record(state, c["turn"], step, name, status, c["revision"], **data)
            return state["execution"][-1]["attempt"]

        # The host defines exact fields and a path allowlist. Never execute supplied code.
        fields = spec["fields"]
        bad = "arguments"
        if isinstance(args, dict):
            bad = next((k for k, t in fields.items() if type(args.get(k)) is not t), None)
            if bad is None:
                bad = next((k for k in args if k not in fields), None)
            if bad is None and "path" in args and args["path"] not in spec.get("scope", []):
                bad = "path"
        # Diagnostic reads cannot reset a pending write correction or vice versa.
        prior = next((r for r in reversed(rows) if r["status"] in ("rejected", "started")
                      and (r["evidence"].get("risk") == "read") == (risk == "read")), None)
        correcting = prior is not None and prior["status"] == "rejected"
        if correcting:
            last = prior["evidence"]
            if last["correction"]:
                return dict(status="hold", field=last["field"])
            if bad is None and not last.get("whole"):
                unchanged = {k:v for k,v in args.items() if k != last["field"]}
                if digest(unchanged) != last["other"]:
                    bad = last["field"]
        if bad is not None:
            other = {k:v for k,v in args.items() if k != bad} if isinstance(args, dict) else {}
            record("rejected", risk=risk, field=bad, other=digest(other),
                   whole=not isinstance(args, dict), correction=correcting)
            return dict(status="rejected", field=bad)

        # A successful action check cannot clear independent acceptance failures.
        failures, retests = [], []
        for row in rows:
            if row["operation"] == "verify" and row["status"] == "failed":
                retests.append(row["attempt"])
            elif row["operation"] == "verify" and row["status"] == "passed":
                retests.clear()
            elif row["status"] == "error" and row["evidence"]["risk"] != "read":
                failures.append(row["attempt"])
            elif row["status"] == "verified" and row["evidence"]["risk"] != "read":
                failures.clear()
        failures.extend(retests)
        key = digest([step, args, c["revision"]])
        effect = digest([key, risk, spec.get("scope"), spec.get("decision"), spec.get("dependencies"), spec.get("acceptance"), c["instructions"], c.get("evidence")])
        if risk != "read":
            for r in rows:
                if r["status"] == "started" and not any(
                        x["attempt"] == r["attempt"] and x["status"] in ("verified", "error", "expected", "cancelled")
                        for x in rows):
                    return dict(status="hold")
                if r["evidence"].get("input") == key and r["status"] in ("error", "verified", "expected"):
                    return dict(status="duplicate" if r["status"] == "verified" and r["evidence"].get("effect") == effect else "hold")

        policy = {k:spec.get(k) for k in ("scope", "dependencies", "acceptance", "decision")}
        escalation = risk != "read" and (risk != "reversible" or len(failures) >= 2 or policy["decision"])
        receipt = None
        if escalation:
            if not policy["scope"] or not policy["acceptance"] or policy["dependencies"] is None:
                return dict(status="hold")
            binding = digest([j.task, j.grant, key, policy, risk, failures, c["instructions"], c.get("evidence")])
            prior = [r for r in rows if r["evidence"].get("binding") == binding]
            if not prior:
                budget = state["consultation"]
                if (not self.advise or not c.get("billing") or budget["remaining"] <= 0
                        or budget["allowance"] not in ("available", "reserved") or not self.active(state)):
                    return dict(status="hold")
                intent = record("asking", binding=binding, policy=policy, failures=failures)
                try:
                    frozen_args = json.dumps(args)
                    answer = self.advise(binding, json.loads(json.dumps(policy)), json.loads(frozen_args))
                    state = j.show()
                    actual = state["consultation"]
                    valid = (valid_astra(answer) and args == json.loads(frozen_args) and answer.get("binding") == binding
                             and answer["provider"] == c["billing"] and answer.get("choice") == "allow"
                             and answer.get("constraints") == policy["scope"]
                             and actual["remaining"] == budget["remaining"] - 1
                             and actual["receipt"] and actual["receipt"] == answer.get("receipt_id")
                             and actual["status"] == "completed" and actual["synthetic"] is False)
                except Exception:
                    state, valid = j.show(), False
                if not self.active(state):
                    return dict(status="hold")
                record("guided" if valid else "unavailable", attempt=intent, binding=binding,
                       receipt=answer["receipt_id"] if valid else None)
                prior = [state["execution"][-1]]
            if prior[-1]["status"] != "guided":
                return dict(status="hold")
            receipt = prior[-1]["evidence"]["receipt"]

        if not self.active(state):
            return dict(status="hold")
        attempt = record("started", input=key, risk=risk, receipt=receipt, required=bool(escalation), policy=policy)
        if not self.active(state):
            record("cancelled", attempt=attempt)
            return dict(status="hold")
        start = time.monotonic()
        # The host supplies a separate read-only regression check for writes.
        exits, output, link = spec["run"](**args)
        if not exits or any(type(code) is not int for code in exits):
            raise ValueError("missing command status, reconcile before retry")
        if risk != "read" and not any(exits):
            if not self.active(j.show()):
                return dict(status="hold")
            retest = spec["check"](**args)
            if type(retest) is not int:
                raise ValueError("missing retest status")
            exits = [*exits, retest]
        code = next((n for n in exits if n), 0)
        expected = risk == "read" and code and exits == spec.get("reproduction")
        status = "expected" if expected else "error" if code else "verified"
        data = dict(input=key, effect=effect, risk=risk, exits=exits, first_error=code, output=output[:512],
                    truncated=len(output)>512, link=link, receipt=receipt,
                    elapsed_ms=round((time.monotonic()-start)*1000))
        record(status, attempt=attempt, **data)
        return dict(status=status, revision=c["revision"], **data)


def scoped_lesson(scope, lesson):
    """User-reviewed Evo proposals only. The host supplies independent case IDs."""
    cases = set(lesson["support"])
    held_out = lesson["counterexample"]
    if (scope and scope == lesson["scope"] and len(cases) >= 2 and all(cases)
            and held_out and held_out not in cases and lesson["control_passed"] is True
            and lesson["approved"] is True):
        return lesson["text"]
    return ""
