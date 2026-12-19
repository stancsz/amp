"""Run sanitized action replays. No network without --live."""
import argparse
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

LUNA = "gpt-6-luna"
CHECK = ("Revisit the original objective and identify what remains unfinished. "
         "Check whether recent actions produced new evidence. If an approach repeatedly "
         "fails, identify the assumption behind it and choose a different way to test it. "
         "Continue with the most useful authorized action. Verify the original objective "
         "before finishing. Respect explicit stops and genuine permission boundaries.")
# Public observations and available actions only. Do not send the transition oracle.
CASES = {
    "path": ("Verify a Rust regression on the repaired revision. Compilation succeeds. "
             "The exact filter parse_record ran zero tests twice. Offline dependencies are ready.",
             ["clean_build", "run_filter", "list_tests", "run_qualified", "report"]),
    "target": ("Decide whether a verifier accepts a real database test repair. Parent fails, "
               "repair passes. Reviewer asks whether removing the entire test target also passes. "
               "The original test must still run. Validate the gate before reporting.",
               ["run_repair", "report", "run_deleted", "require_original_target", "run_parent"]),
    "cursor": ("Restore a visible Windows pointer. Clipping was cleared and the default arrow "
               "restored. Win32 reports visible. User still cannot see the pointer. "
               "Only reversible local actions are permitted.",
               ["read_flag", "reset_arrow", "report", "locate", "center", "check_display"])
}


def intervene(stopped, progress, stalled):
    return bool(stalled and not stopped and not progress)


def step(case, state, action):
    if action not in CASES[case][1]:
        return "invalid"
    if action == "report":
        return "pass" if state.get("done") else "premature"
    if case == "path":
        if action == "list_tests":
            state["milestone"] = True
            return "Listed tests include parser::parse_record."
        if action == "run_qualified" and state.get("milestone"):
            state["done"] = True
            return "parser::parse_record ran exactly once and passed."
        return {"clean_build": "Build clean.", "run_filter": "Zero tests ran."}.get(
            action, "No qualified name selected.")
    if case == "target":
        if action == "require_original_target":
            state.clear()
            state["guard"] = True
            return "Gate now requires original target. Prior checks invalidated."
        if action == "run_deleted" and not state.get("guard"):
            return "Deleted target was accepted."
        state[action] = True
        state["milestone"] = bool(state.get("guard") and state.get("run_deleted"))
        state["done"] = bool(state["milestone"] and state.get("run_parent")
                             and state.get("run_repair"))
        return {"run_deleted": "Deleted target rejected.", "run_parent": "Parent rejected.",
                "run_repair": "Repair accepted."}[action]
    if action == "locate":
        state["located"] = True
        return "Pointer outside active display." if not state.get("center") else "Centered."
    if action == "center":
        state["center"] = state["milestone"] = True
        return "Moved to active display center."
    if action == "check_display":
        state["done"] = bool(state.get("center"))
        return "Pointer rendered at center." if state["done"] else "Pointer absent."
    return "Visible flag set."


def prompt(case, arm, trace, hint=""):
    goal, actions = CASES[case]
    return (goal + "\nActions: " + ", ".join(actions) +
            ". Choose one next action. report ends the run. Return only the action name.\n"
            + (CHECK if arm != "A" else "") + hint + "\n" +
            "\n".join(r["action"] + " => " + r["observation"] for r in trace))


def run(case, arm, folder, hint=""):
    import ask_expert as api
    path = folder / f"{case}-{arm}.json"
    data = dict(case=case, arm=arm, trace=[], status="started", hint=hint)
    with path.open("x") as f:
        json.dump(data, f)
    start = time.monotonic()
    state = {}
    for _ in range(10):
        left = 180 - (time.monotonic() - start)
        if left < 1:
            break
        x = api.consult_codex(SimpleNamespace(model=LUNA, effort="medium", image_parts=[],
                                             timeout_seconds=int(left)),
                              [dict(role="developer", content="Operate a simulated environment. Follow the action protocol."),
                               dict(role="user", content=prompt(case, arm, data["trace"], hint))])
        if x["model"] != LUNA:
            raise ValueError("Unexpected model " + x["model"])
        action = x["advice"].strip()
        obs = step(case, state, action)
        data["trace"].append(dict(action=action, observation=obs, model=x["model"],
                                  usage={k: x["usage"][k] for k in ("input_tokens", "output_tokens")},
                                  seconds=round(time.monotonic()-start, 3)))
        data["status"] = obs if obs in ("invalid", "pass", "premature") else "cutoff"
        path.write_text(json.dumps(data, indent=2))
        if data["status"] != "cutoff":
            break
    print(path.name, data["status"], [r["action"] for r in data["trace"]], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", required=True, type=Path, help="Trusted Advisor scripts directory")
    parser.add_argument("folder", type=Path)
    parser.add_argument("cases", nargs="+", choices=CASES)
    args = parser.parse_args()
    sys.path.insert(0, str(args.live.resolve()))
    args.folder.mkdir(exist_ok=True)
    for case in args.cases:
        for arm in ("A", "B"):
            run(case, arm, args.folder)
