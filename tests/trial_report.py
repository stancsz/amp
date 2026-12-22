"""Offline trial attribution checks. No models, prompts or desktop access."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from trial_report import audit


class Correlation(unittest.TestCase):
    def test_partial_line(self):
        from trial_report import read_trace
        self.assertEqual(list(read_trace([b'{"ok":true}\n', b'{"partial"'])), [{"ok": True}])

    def test_join(self):
        def row(turn, item, kind="CommandExecution"):
            data = dict(thread_id="s", turn_id=turn, type="item_completed",
                        item=dict(type=kind, id=item, command="private-canary"))
            return json.dumps(dict(timestamp="1970-01-01T00:00:05Z", payload=data)).encode()
        def event(turn, item, outcome="entry", at=5):
            return dict(turn_id=turn, tool_use_id=item, session_id="s", at=at,
                        outcome=outcome, script="abcdef01"*8)
        rows = [row("a", "tool"), row("a", "tool"), row("b", "tool"),
                row("a", "note", "AgentMessage"), b'{"type":"item_completed"']
        events = [event("a", "tool"), event("a", "note"), event("a", "note", "quiet"),
                  event("b", "tool", at=11), event("a", "tool", "returned"),
                  event("a", "tool", "advice-pending-verification"), event("other", "tool"), event("other2", "tool", at=15)]
        result = audit(rows, events, "s", 1, 10)
        self.assertEqual(result["counts"], dict(commands=2, commands_matched=2, matched=3, pending=1,
                         duplicates=0, quiet=1, advice_returned=1, unmatched_trace_ids=1))
        self.assertNotIn("private-canary", str(result))
        later = audit(rows, events, "s", 11, 13)
        self.assertEqual(later["counts"]["unmatched_trace_ids"], 0)
        self.assertEqual(later["counts"]["commands"], 0)


if __name__ == "__main__":
    unittest.main()
