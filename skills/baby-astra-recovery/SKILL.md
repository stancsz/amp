---
name: baby-astra-recovery
description: Recover when repeated actions yield the same evidence, a verified result is disputed, or the agent has lost the original goal.
---

# Recover without extending a finished task

Check stop requests, permissions and the original acceptance criteria first. If every condition is verified, report and finish immediately. If permission is missing, pause. If the next useful check is known, do it without a hint.

Compare the last two actions and observations. A slow job or a changed observation alone is not a stall. Name the assumption that survived repeated failure. Check a cheap alternative such as the actual test name, supported command, active window or rendered state.

If still blocked, ask for one check whose possible outcomes lead to different actions. Include the objective, last verified state and failed assumption. Perform the authorized check once. Re-evaluate completion before any more work. If still unresolved, report the blocker and evidence. Do not schedule reminders or repeated calls.

## Offline example

Validate one sanitized packet via `babyastra validate --request -` on stdin if available. Use --provider codex only with an enabled build and explicit authorization for all supplied data. Never use fake output as advice or retry automatically.

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "What observation distinguishes a stale status from an off-screen cursor?",
  "evidence": [
    "The tool twice reported success.",
    "The user still cannot see the cursor."
  ],
  "constraints": [
    "Read-only observation."
  ],
  "payload": {}
}
```
