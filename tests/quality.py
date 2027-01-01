"""Ordered offline routing replay. Use --capture only on 3de9224."""
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path("skills/amp/scripts").resolve()))
import checkpoints as cp

# Case, checkpoint, first dependent action, required tier, omitted dispatch.
cases = [
    ("routine", "commitment", "fix typo", None, False),
    ("split", "decomposition", "assign parsing", "strong", False),
    ("criterion", "acceptance", "replace oracle", "strong", False),
    ("failed check", "recovery", "switch parser", "strong", False),
    ("skipped", "commitment", "change format", "strong", True),
]


def replay():
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp).resolve() / "result"
        source.write_text("failed")
        for case, kind, action, expected, skip in cases:
            event = dict(id=kind, kind=kind, problem=case, choice=action, question="Proceed?",
                         material=kind != "recovery" and bool(expected), reason="routine",
                         failures=int(kind == "recovery"), attempt="one", minutes=0, related=False,
                         negligible=False, sol_failed=False, consequential=kind == "recovery",
                         evidence={str(source): cp.digest(source)})
            if kind == "acceptance":
                event.update(local_check="inspect", local_result="looks good")
            decision = cp.evaluate(event)
            yield [case, expected, [decision["status"], decision["tier"]],
                   "missed" if skip else "offline", action]


rows = list(replay())
print(json.dumps(rows, indent=2))
if "--capture" not in sys.argv:
    baseline = json.loads(Path(__file__).with_suffix(".json").read_text())
    assert len(rows) == len(baseline)
    for old, current in zip(baseline, rows):
        assert old[:2] + old[3:] == current[:2] + current[3:]
        expected = current[1]
        assert current[2] == ["CONSULT_REQUIRED" if expected else "NOT_APPLICABLE", expected]
