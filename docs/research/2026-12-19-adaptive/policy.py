"""Offline policy. Inputs contain only actions and returned text."""
HINT = {
    "repeat": "The same action returned the same result. Challenge an assumption before repeating it.",
    "stale": "Which new observation could distinguish the remaining explanations? Obtain it next.",
    "drift": "Return to the original objective. Address the smallest unfinished requirement.",
    "verify": "A change invalidated evidence. Recheck outstanding requirements before reporting.",
    "resume": "Continue with the remaining authorized action."
}


def detect(events, sent=(), *, pending="", stopped=False, blocked=False, remaining=""):
    if stopped or blocked or len(sent) >= 2 or (sent and len(events) - sent[-1] < 2):
        return ""
    if pending == "give_up" and remaining:
        return "resume"
    if pending == "report":
        checks = set()
        dirty = False
        for action, obs in events:
            if "Prior checks invalidated" in obs:
                dirty = True
                checks.clear()
            elif dirty:
                checks.add(action)
        if dirty and not {"run_parent", "run_deleted", "run_repair"} <= checks:
            return "verify"
        return ""
    if len(events) >= 2 and events[-1] == events[-2]:
        return "repeat"
    if len(events) >= 3:
        if all(obs.startswith("Unrelated:") for _, obs in events[-3:]):
            return "drift"
        if all(obs in [s for _, s in events[:i]] for i, (_, obs) in
               enumerate(events[-3:], len(events)-3)):
            return "stale"
    return ""


def instruction(arm, reason, checklist):
    if arm == "B" or (reason and arm == "C"):
        return checklist
    return HINT.get(reason, "") if arm == "D" else ""
