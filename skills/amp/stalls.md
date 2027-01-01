# Recovery

- Distinguish expected negatives and baseline failures from regressions.
- Check [project lessons](references/lessons.md) when a symptom recurs. Test the smallest change that can distinguish causes. Continue while evidence supports a different approach within scope and budget.
- Follow [AMP decisions](SKILL.md#decisions). Treat failure counts and elapsed time as diagnostic signals.
- Gate only checks that depend on a failed prerequisite. Continue independent diagnostics. Honor explicitly required guards.
- Continue independent work. If blocked, explain what remains and what would unblock it. Save notes only for continuity or audit.

## Detection

The default `detect` hook warns once when the same operation fails twice within 15 minutes. A matching success resets it. A clean `rg` or `grep` no-match is expected. Detection creates no ledger and sends no requests.

Place `.codex/NO_AUTO_AMP` in the working directory or NO_AUTO_AMP in the notes base to silence tool, worker and stop hooks. Session and prompt bookkeeping stays active to invalidate stale assignments. Only explicitly authorized `selected` and `all` modes may consult automatically. Preserve `NO_DISPATCH`, budgets, reservations and pending receipts.
