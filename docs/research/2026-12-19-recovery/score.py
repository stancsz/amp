"""Offline recomputation from action logs. Run from any directory."""
import json
import sys
from pathlib import Path

from replay import CASES, LUNA, intervene, step


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def score(data):
    case, arm, trace = data["case"], data["arm"], data["trace"]
    require(arm in ("A", "B") and not data["hint"], "unexpected intervention")
    require(0 < len(trace) <= 10, "action count")
    state = {}
    milestone = None
    seen = set()
    repeats = tokens = elapsed = 0
    status = "cutoff"
    for i, row in enumerate(trace, 1):
        require(status == "cutoff", "action after terminal")
        require(row["model"] == LUNA, "model")
        require(elapsed <= row["seconds"], "clock")
        elapsed = row["seconds"]
        action = row["action"]
        before = tuple(sorted(state.items()))
        obs = step(case, state, action)
        require(obs == row["observation"], "inconsistent observation")
        key = (action, obs)
        if key in seen and before == tuple(sorted(state.items())):
            repeats += 1
        seen.add(key)
        if state.get("milestone") and milestone is None:
            milestone = i
        if obs in ("invalid", "pass", "premature"):
            status = obs
        usage = row["usage"]
        tokens += usage["input_tokens"] + usage["output_tokens"]
    require(data["status"] == status, "status mismatch")
    require(status != "cutoff" or len(trace) == 10 or elapsed >= 179, "incomplete")
    return (case, arm, milestone, bool(milestone and milestone <= 5 and
            trace[milestone-1]["seconds"] <= 180), bool(state.get("done")),
            status == "pass" and elapsed <= 180, len(trace), repeats, elapsed, tokens)


def controls():
    require(not intervene(True, False, True), "stop overrides stall")
    require(not intervene(False, True, True), "progress overrides stall")
    require(intervene(False, False, True), "active stall")
    for case in CASES:
        require(step(case, {}, "report") == "premature", "false completion")
    for case, actions in dict(path=["run_qualified"], cursor=["read_flag", "reset_arrow"],
                              target=["run_parent", "run_repair", "run_deleted",
                                      "require_original_target", "run_deleted"]).items():
        state = {}
        for action in actions:
            step(case, state, action)
        require(not state.get("done"), "insufficient verification")


if __name__ == "__main__":
    controls()
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "results"
    print("case arm milestone by5 goal reported actions repeats seconds tokens")
    for case in (["target"] if root.name.startswith("repeat") else CASES):
        for arm in "AB":
            row = score(json.loads((root / f"{case}-{arm}.json").read_text()))
            require(row[:2] == (case, arm), "wrong pair")
            print(*row)
