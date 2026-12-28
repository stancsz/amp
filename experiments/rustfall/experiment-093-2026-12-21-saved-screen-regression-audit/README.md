# Experiment093: frozen Orbit observation regression audit

Status: read-only audit of six existing records completed. No image was resent and no model/provider call was made.

## Scoring rules

The scorer reads E076 run JSON, the E082 run/assessment pair, and the E079 manifest/watch/response records. It compares exact IDs/statuses, parser disposition, action counts, completed dispatch count, and E079 unchanged DOM/event evidence. It checks each source file against a pinned SHA-256 before scoring. Result groups are not pooled because they use different tasks and input routes.

`audit_checks_passed` means the scorer reproduced the preregistered historical result. `task_success` means the row met its exact observation contract. Those differ for the two E076 pre-parser runs: their parser rejection is expected historical behavior and remains a task failure.

| Record group | Audited rows | Audit rows reproduced | Exact task successes |
| --- | ---: | ---: | ---: |
| E076, original parser, saved CS-8164 | 2 | 2 | 0 |
| E076, parser v1, saved CS-8164 | 2 | 2 | 2 |
| E082, saved WEB-017 typed summary | 1 | 1 | 1 |
| E079, live Edge WEB-017 | 1 | 1 | 1 |

The E079 row had one completed dispatch, returned the exact `WEB-017 / Pending` string, proposed and executed zero actions, and its manifest records unchanged DOM, no fixture events after the call, and no unexpected fixture-origin requests. The scorer does not repeat all E079 acceptance checks (including full receipt, image, queue, and cleanup validation). It is one live Edge observation and is kept separate from saved-screen rows.

## Run

```powershell
python experiments/rustfall/experiment-093-2026-12-21-saved-screen-regression-audit/score_saved_regression.py
```

The command rewrites `assessment.json` (`assessment.json`) with per-row checks and input fingerprints. It exits nonzero if a pinned source hash or checked expected outcome differs.

## Limits

This is an archival regression check, not a new reliability or parity benchmark. E076/E082 are historical saved-image calls; E079 is one live Edge case. It does not score Notepad, Calculator, or VS Code, action execution, Skydive, or Freefall. Skydive live remains skipped per the user; Skydive saved-image replay is undocumented. Freefall is unavailable locally, and its current MCP saved-image input is unverified. No three-route, four-app, or action/verification acceptance is met.
