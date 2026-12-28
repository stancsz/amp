"""Test-only verbatim excerpts from retired swarm_runtime.py.
Source SHA256 d352b702a369dab35dce0a65ba1d42c08a1e4998f3e0ca2ba41822615f7d6474
"""
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

def normalize_scope(scope):
    if not isinstance(scope, list) or not scope or len(scope) > 100:
        raise ValueError("each assignment needs explicit workspace paths")
    result = []
    for entry in scope:
        if not isinstance(entry, str) or not entry or "\\" in entry or ":" in entry:
            raise ValueError("scope must use relative forward-slash paths")
        if any(part in {"", ".", "..", ".amp", ".git"} for part in entry.split("/")):
            raise ValueError("scope must stay within the approved workspace")
        result.append(entry.casefold() if os.name == "nt" else entry)
    return result

def scopes_overlap(left, right):
    return any(a == b or a.startswith(b + "/") or b.startswith(a + "/")
               for a in normalize_scope(left) for b in normalize_scope(right))

class Mission:
    """Durable bounded scheduling. Only the coordinator mutates mission state."""
    def __init__(self, state, persist, decide, execute, guard, limit, capacity=2):
        self.state, self.persist, self.decide = state, persist, decide
        self.execute, self.guard, self.limit = execute, guard, limit
        self.capacity = max(1, min(capacity, limit))

    def run(self):
        items = self.state.setdefault("items", [])
        if any(item["status"] == "running" for item in items):
            raise RuntimeError("uncertain running assignments; reconcile before dispatch")
        while not self.state.get("complete"):
            self.guard()
            decision = self.decide(self.state)
            if (not isinstance(decision, dict) or type(decision.get("complete")) is not bool
                    or not isinstance(decision.get("summary"), str)
                    or not decision["summary"].strip() or not isinstance(decision.get("items"), list)):
                raise RuntimeError("invalid orchestrator decision")
            additions = []
            known = {item["id"] for item in items}
            for item in decision["items"]:
                if (not isinstance(item, dict) or not {"id", "goal", "scope"} <= set(item)
                        or set(item) - {"id", "goal", "scope", "mode"}
                        or item.get("mode", "work") not in {"work", "verify"}
                        or not isinstance(item["id"], str) or not re.fullmatch(r"[a-z0-9-]{1,48}", item["id"])
                        or item["id"] in known or not isinstance(item["goal"], str)
                        or not item["goal"].strip() or len(item["goal"]) > 4000):
                    raise RuntimeError("invalid or duplicate mission assignment")
                normalize_scope(item["scope"])
                known.add(item["id"])
                additions.append({**item, "status": "queued"})
            if len(items) + len(additions) > self.limit:
                raise RuntimeError("mission assignment budget exhausted")
            if decision["complete"] and (additions or any(
                    item["status"] in {"queued", "running", "blocked"} for item in items)):
                raise RuntimeError("cannot complete while queued or blocked assignments remain")
            for item in items:
                if item["status"] == "reported":
                    item["status"] = "consumed"
                    item["decision"] = decision["summary"]
            items.extend(additions)
            self.state["summary"] = decision["summary"]
            if decision["complete"]:
                self.state["complete"] = True
                self.persist()
                break
            self.persist()
            queued = [item for item in items if item["status"] == "queued"]
            if not queued:
                raise RuntimeError("mission has no runnable assignments; inspect blockers")
            batch = []
            for item in queued:
                if len(batch) < self.capacity and all(
                        not scopes_overlap(item["scope"], other["scope"]) for other in batch):
                    batch.append(item)
            self.guard()
            for item in batch:
                item["status"] = "running"
            self.persist()
            with ThreadPoolExecutor(max_workers=len(batch)) as pool:
                futures = {pool.submit(self.execute, dict(item)): item for item in batch}
                for future in as_completed(futures):
                    item = futures[future]
                    try:
                        report = future.result()
                        if not isinstance(report, dict) or not report.get("evidence"):
                            raise RuntimeError("assignment returned no evidence")
                        item.update(status="reported", report=report)
                    except Exception as exc:
                        item.update(status="blocked", blocker=str(exc))
                    self.persist()
            # Every return is presented to the Orchestrator before another dispatch.
        return self.state


def checks_passed(checks, results):
    return (bool(checks) and isinstance(results, list) and len(results) == len(checks)
            and all(isinstance(row, dict) and row.get("argv") == argv and row.get("exit_code") == 0
                    and not row.get("timeout") for argv, row in zip(checks, results)))
