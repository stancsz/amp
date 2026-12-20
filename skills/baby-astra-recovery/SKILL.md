---
name: baby-astra-recovery
description: Recover when repeated actions yield the same evidence, a verified result is disputed, or the agent has lost the original goal.
---

# Recover without extending a finished task

## Blocking recovery gate

On entry, read the latest failure evidence, including an inherited handoff. An evidence-free timeout or two same-cause failures on a runnable task blocks broad execution. The next execution MUST be a smaller, discriminating check of the failed prerequisite. For an identity timeout, run identity-only verification on the intended target first. Source edits do not discharge this gate. Broad execution is forbidden until that direct check passes; if it fails, change the diagnostic path again. Verify targeted repairs before full acceptance. When the main Baby Astra skill is available, use its recovery gate wrapper for shell-executable broad QA; otherwise enforce the same serial preflight locally. Never run a broad command directly while its prerequisite remains unverified.

Check stop requests, permissions and the original acceptance criteria first. If every condition is verified, report and finish immediately. If permission is missing, pause. If the next useful check is known, do it without a hint.

## Mandatory path change

Compare the last two actions, observations, last verified progress, owner, elapsed time and dependencies. Continue healthy jobs. Reconcile existing jobs, receipts and artifacts before redispatching. When external capacity is unavailable, preserve work, continue independent authorized work and report the dependency.

An inherited or new timeout invokes the blocking recovery gate above. Identify the failed assumption and execute the smallest authorized check that distinguishes it from an alternative before expanding scope. For broad QA, prove environment, target identity and one real artifact first. For a repair, retest the known failure first. Record one line with the failed assumption, changed action, expected evidence and actual result. Batch independent checks and reuse verified evidence.

If the next check is unclear, ask Baby Astra for one path-changing action with a concrete pass condition. Include the objective, owner, last verified progress, elapsed time, failed assumption, remaining acceptance gates and dependency state. Execute the authorized check and verify its result. Resume the original task; a preflight satisfies only its own gate. Stop immediately when all original gates pass. If no authorized action can advance them, report the specific blocker and evidence. Do not schedule reminders or repeated calls.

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
