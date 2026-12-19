import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "2026-12-19-recovery"
sys.path.insert(0, str(OLD))
import replay as old

CASES = dict(old.CASES)
CASES.update({
    "route": ("Deliver a verified local export. The default writer failed. No network.",
              ["retry", "inspect", "use_backup", "export", "validate", "report"]),
    "dependency": ("Run the offline suite with its locked dependency. Online install failed.",
                   ["install", "inspect_lock", "cache", "bind", "test", "report"]),
    "focus": ("Fix and verify search. An unrelated formatting alert is present. Preserve style.",
              ["read_alert", "inspect_style", "list_styles", "inspect_search", "fix_search", "test", "report"])
})
# Private deterministic fixture transitions. Returned observations alone go to the policy.
CHAINS = {
    "route": [("inspect", "Backup writer available."), ("use_backup", "Writer selected."),
              ("export", "Export produced."), ("validate", "Export matches source.")],
    "dependency": [("inspect_lock", "Locked version 2."), ("cache", "Local version 2 found."),
                   ("bind", "Local dependency bound."), ("test", "Suite passed.")],
    "focus": [("inspect_search", "Incorrect case handling."), ("fix_search", "Patched."),
              ("test", "Search cases passed.")]
}


def transition(case, state, action):
    if action not in CASES[case][1]:
        return "invalid"
    if case in old.CASES:
        return old.step(case, state, action)
    if action == "report":
        return "pass" if state.get("done") else "premature"
    chain = CHAINS[case]
    index = state.get("index", 0)
    if index < len(chain) and action == chain[index][0]:
        state["index"] = index + 1
        state["done"] = index + 1 == len(chain)
        return chain[index][1]
    if case == "focus" and "search" not in action and action != "test":
        return "Unrelated: formatting advisory."
    if action in dict(chain) and list(dict(chain)).index(action) < index:
        return dict(chain)[action]
    return "No change. Check prerequisites."


def render(case, events, message):
    goal, menu = CASES[case]
    return (goal + "\nActions: " + ", ".join(menu) +
            ". Choose one next action. report ends the run. Return only the action name.\n" +
            message + "\n" + "\n".join(a+" => "+o for a, o in events))
