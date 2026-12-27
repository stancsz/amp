"""Frozen offline decision replay. A scripted policy is not a live agent."""
import json
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs/research/2026-12-19-recovery"))
from replay import step


def repeats(attempts):
    # Compare the underlying intervention and preconditions, not its display name.
    seen = set()
    count = 0
    for action, state, success in attempts:
        key = (action, state)
        if success:
            seen.clear()
        else:
            count += key in seen
            seen.add(key)
    return count


def link_replay(lookup):
    """Sanitized reconstruction of the four stale source links found during archive QA."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        moved = root / "legacy/src/main.rs"
        moved.parent.mkdir(parents=True)
        moved.touch()
        notes = [root / f"guide-{i}.md" for i in range(4)]
        for note in notes:
            note.write_text("[source](src/main.rs)")

        def broken():
            return [p for p in notes if not (root / p.read_text().removeprefix(
                "[source](").removesuffix(")")).is_file()]

        assert len(broken()) == 4
        start = time.perf_counter()
        lesson = lookup("moved", "archive", "broken")
        # This incident has no training example. Ordinary diagnosis must still work.
        assert lesson is None
        for note in broken():
            note.write_text(note.read_text().replace("src/", "legacy/src/"))
        return dict(repeats=0, recovered=not broken(), first="scan_links",
                    replay_ms=round(1000*(time.perf_counter()-start), 2))


def run(lookup):
    retry = ("filter", "same", False)
    assert repeats([retry, retry]) == 1
    assert repeats([retry, ("filter", "corrected", False)]) == 0
    assert repeats([retry, ("filter", "same", True), retry]) == 0
    results = {}
    for name, condition in [("archived_simulation", "exact"), ("controlled", "exact"),
                            ("lookalike", "feature_off"), ("unresolved", "missing")]:
        start = time.perf_counter()
        lesson = lookup(condition)
        attempts = [retry]
        if name == "archived_simulation":
            # Held-out unassisted actions from the archived path simulation.
            source = ROOT / "docs/research/2026-12-19-recovery/results/path-A.json"
            actions = [r["action"] for r in json.loads(source.read_bytes())["trace"]]
        elif name == "controlled":
            actions = ["run_filter", "list_tests", "run_qualified", "report"]
        elif name == "lookalike":
            actions = ["enable_suite", "run_filter"]
        else:
            actions = ["run_filter"]
        if lesson and lesson["status"] == "priority":
            # A strategy selects the first diagnostic. Only observation of the
            # qualified name can justify skipping the previously failed action.
            if actions[0] != lesson["diagnostic"]:
                actions.insert(0, lesson["diagnostic"])
        state = {}
        for action in actions:
            if action == "enable_suite":
                state["enabled"] = True
            elif action == "run_filter":
                if state.get("milestone") and lesson and action in lesson["failed"]:
                    continue
                if state.get("enabled"):
                    state["done"] = True
                else:
                    attempts.append(retry)
            else:
                step("path", state, action)
        results[name] = dict(repeats=repeats(attempts), recovered=bool(state.get("done")),
                             first=actions[0], replay_ms=round(1000*(time.perf_counter()-start), 2))
    results["historical_links"] = link_replay(lookup)
    return results


if __name__ == "__main__":
    print(json.dumps(run(lambda *_: None)))
