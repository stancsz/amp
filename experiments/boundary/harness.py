"""Offline scripted single-host paired runner. Never dispatches network requests."""
import hashlib
import json
import os
from pathlib import Path


def save(path, value):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(value, f, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


class AdvisorBudget:
    def __init__(self, arm, tokens, calls):
        self.arm, self.tokens, self.calls = arm, tokens, calls
        self.reserved = self.used = self.count = 0
        self.unknown = False

    def reserve(self, amount):
        if (self.arm != "amp" or self.unknown or type(amount) is not int or amount <= 0
                or self.count >= self.calls or self.used + self.reserved + amount > self.tokens):
            raise ValueError("advisor budget denied")
        self.reserved += amount
        self.count += 1

    def reconcile(self, reserved, actual):
        if (type(reserved) is not int or reserved <= 0 or reserved > self.reserved
                or type(actual) is not int or actual < 0 or actual > reserved):
            self.unknown = True
            raise ValueError("advisor usage unknown")
        self.reserved -= reserved
        self.used += actual


def run(root, task, arm, provider, oracle, cap=3, tokens=100):
    if arm not in ("solo", "amp") or not task.isalnum() or cap < 1 or tokens < 1:
        raise ValueError("invalid configuration")
    directory = Path(root) / task / arm
    directory.mkdir(parents=True, exist_ok=True)
    ledger = directory / "ledger.json"
    config = {"task": task, "arm": arm, "cap": cap, "tokens": tokens}
    state = json.loads(ledger.read_text()) if ledger.exists() else {
        "config": config, "attempts": [], "used": 0, "state": "queued"}
    if state["config"] != config:
        raise ValueError("configuration changed")
    if state["state"] == "running":
        state["state"] = "quarantined"
        save(ledger, state)
    if state["state"] not in ("queued", "retry"):
        replay(directory, oracle)
        return state
    while len(state["attempts"]) < cap:
        remaining = tokens - state["used"]
        if remaining <= 0:
            state["state"] = "budget-exhausted"
            break
        n = len(state["attempts"]) + 1
        state["state"] = "running"
        state["pending"] = n
        save(ledger, state)
        try:
            artifact, usage = provider(n, remaining)
        except (TimeoutError, ConnectionError, ValueError, TypeError):
            state["state"] = "quarantined"
            save(ledger, state)
            return state
        if type(usage) is not int or usage < 0 or usage > remaining:
            state["state"] = "quarantined"
            save(ledger, state)
            return state
        if not isinstance(artifact, bytes):
            state["state"] = "quarantined"
            save(ledger, state)
            return state
        name = f"attempt-{n}.bin"
        path = directory / name
        with path.open("wb") as f:
            f.write(artifact)
            f.flush()
            os.fsync(f.fileno())
        verdict = bool(oracle(artifact))
        state["attempts"].append({"file": name, "sha256": hashlib.sha256(artifact).hexdigest(),
                                  "usage": usage, "accepted": verdict})
        state["used"] += usage
        state.pop("pending", None)
        state["state"] = "accepted" if verdict else "retry"
        save(ledger, state)
        if verdict:
            return state
    if state["state"] == "retry":
        state["state"] = "rejected"
    save(ledger, state)
    return state


def replay(directory, oracle):
    directory = Path(directory)
    state = json.loads((directory / "ledger.json").read_text())
    for n, row in enumerate(state["attempts"], 1):
        if row["file"] != f"attempt-{n}.bin":
            raise ValueError("invalid artifact path")
        data = (directory / row["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != row["sha256"] or bool(oracle(data)) != row["accepted"]:
            raise ValueError("replay mismatch")
    if sum(r["usage"] for r in state["attempts"]) != state["used"]:
        raise ValueError("usage mismatch")
    return state
