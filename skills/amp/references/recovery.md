# Recover without extending a finished task

Consult when competing diagnoses imply different recovery actions. Skip advice when a discriminating check is already known.

Follow the [blocking recovery gate](../SKILL.md) before broad execution.

Separate a wrong diagnosis from a failed implementation. Check whether the patch actually applied the proposed change within scope and parses. Fix a known syntax or scope error locally. If the cause remains disputed and the consultation is available, send the smallest failing input, expected and actual results, last passing behavior and competing explanations. Ask for one experiment with a prediction for each cause. Run it, then retest the original failure and the behavior that must survive.

Check stop requests, permissions and the original acceptance criteria first. If every condition is verified, report and finish immediately. If permission is missing, pause. If the next useful check is known, do it without a hint.

## Resume safely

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
