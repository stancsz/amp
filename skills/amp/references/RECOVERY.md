# Recover without extending a finished task

Consult when competing diagnoses imply different recovery actions. Skip advice when a discriminating check is already known.

Follow the [blocking recovery gate](../SKILL.md) before broad execution.

Separate a wrong diagnosis from a failed implementation. Check whether the patch actually applied the proposed change within scope and parses. Fix a known syntax or scope error locally. If the cause remains disputed and the consultation is available, send the smallest failing input, expected and actual results, last passing behavior and competing explanations. Ask for one experiment with a prediction for each cause. Run it, then retest the original failure and the behavior that must survive.

Check stop requests, permissions and the original acceptance criteria first. If every condition is verified, report and finish immediately. Honor a user pause across the task. If an upload is forbidden, skip that upload and continue permitted local checks. If the next useful check is known, do it without a hint.

## Resume safely

On a user pause, stop immediately. Otherwise reconstruct the active goal from the request and subsequent changes. Read Mission, Focus and Return to in scratch, reconstructing missing lines from the request and evidence. Recheck the last result and test the parent outcome before resuming a detour. A successful preflight or accepted handoff closes only that step. Continue the highest-priority actionable outcome.

Example handoff for an optional journal. Use the same task ID and check `consultation.once` beside scratch. Run `amp task show JOURNAL`. If the allowance is reserved, a replacement export is at version 2 and advice to reopen it is pending, reopen the replacement locally. Append `act` for the advice ID then `observe` for the actual version 2 result. Check `next` again. Only a ready final review can spend the reservation. Run `amp task --help` for all numbered examples.

A changed or contradicted fact needs a fresh rejection or block if it still applies. If `next.verify_review` reappears after changes, recheck the same advice locally before confirming it. A missing result after intent means diagnose locally.

Check the owner, last verified progress and dependencies. Continue healthy jobs. Reconcile existing jobs, receipts and artifacts before redispatching. When external capacity is unavailable, preserve work and continue independent authorized checks.

Apply the shared recovery gate. If the next action is unclear, include the objective, owner, elapsed time, failed assumption, remaining acceptance criteria and dependencies in the shared consultation. Request one action with an observable pass condition. Verify the result and resume the original task. A preflight satisfies only its own prerequisite. Do not schedule reminders or repeated calls.

When measuring recovery compare independently accepted work units. Record elapsed time, stall-to-evidence time, evidence-free timeouts, rework and external blocked time. A fixed duration or call count alone cannot establish a stall or a speedup.

## Offline example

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
