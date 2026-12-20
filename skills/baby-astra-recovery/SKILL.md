---
name: baby-astra-recovery
description: Recover when repeated actions yield the same evidence, a verified result is disputed, or the agent has lost the original goal.
---

# Recover without extending a finished task

Check stop requests, permissions and the original acceptance criteria first. If every condition is verified, report and finish immediately. If permission is missing, pause. If the next useful check is known, do it without a hint.

Compare the last two actions and observations. Check the last meaningful artifact or acceptance result, current owner, elapsed time and dependency status. A slow job with observable progress can continue. A runnable idle task, repeated same-cause failure or evidence-free timeout calls for a different next check. Reconcile existing jobs, receipts and artifacts before redispatching. If external capacity is unavailable, preserve work, continue independent authorized work if available and report the dependency; repeated advice cannot release capacity.

Name the assumption that survived repeated failure. Check a cheap alternative such as the actual test name, supported command, active window or rendered state. If broad QA timed out, first prove the test environment, target identity and one observable artifact. If a fix addresses known review deltas, retest those deltas before broader acceptance.

If still blocked, ask for one check whose possible outcomes lead to different actions. Include the objective, owner, last verified progress, elapsed time, failed assumption, remaining acceptance gates and relevant dependency state. Perform the authorized check once and verify the new evidence. Resume the original task if recovered. A failed or partial check leaves its gate open; distinguish the smaller preflight from end-to-end acceptance. Re-evaluate completion before any more work. If no authorized action can advance the task, report the specific blocker and evidence. Do not schedule reminders or repeated calls.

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
