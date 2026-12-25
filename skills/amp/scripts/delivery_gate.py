"""AMP Delivery Gate. Evaluate a worker's explicit checklist without external access."""
import json
import sys


def require(condition):
    if not condition:
        raise ValueError("Incomplete or inconsistent delivery checklist")


def present(value):
    return isinstance(value, str) and bool(value.strip())


def decide(report):
    require(isinstance(report, dict))
    if report.get("stop") is True:
        return "STOP", []
    require(report.get("stop", False) is False)
    expected = report.get("required")
    rows = report.get("outcomes")
    require(isinstance(expected, list) and expected and all(map(present, expected)))
    require(isinstance(rows, dict) and len(expected) == len(rows) and set(expected) == set(rows))
    actions, gaps = [], []
    for name in expected:
        row = rows[name]
        require(isinstance(row, dict))
        state = row.get("state")
        if state == "ready":
            require(present(row.get("next")) and row.get("authorized") is True)
            actions.append([name, row["next"]])
        elif state == "verified":
            require(present(row.get("evidence")) and row.get("current") is True)
            require("next" not in row)
        else:
            require(state in ("paused", "permission", "input", "preference", "exhausted", "running"))
            require("next" not in row and present(row.get("evidence")) and present(row.get("unlock")))
            if state == "exhausted":
                routes = row.get("routes")
                require(isinstance(routes, list) and len(routes) <= 2 and all(map(present, routes)))
                require(len({r.strip().casefold() for r in routes}) == len(routes))
                require(len(routes) == 2 or present(row.get("why_no_route")))
            gaps.append([name, state, row["unlock"]])
    if actions:
        return "CONTINUE", actions
    return ("HOLD", gaps) if gaps else ("COMPLETE", [])


if __name__ == "__main__":
    try:
        decision, details = decide(json.load(sys.stdin))
    except ValueError as exc:
        print(json.dumps({"decision": "REASSESS", "error": str(exc)}))
        sys.exit(2)
    print(json.dumps({"decision": decision, "details": details}))
    sys.exit(1 if decision == "CONTINUE" else 0)
