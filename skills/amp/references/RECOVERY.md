# Recover without extending a finished task

Consult when competing diagnoses imply different recovery actions and local evidence cannot settle the choice. Skip advice when a discriminating check is already known. Use the [decision checkpoints](checkpoints.md) for proactive recovery. At two failures or 15 stalled minutes, use Sol to distinguish causes. Escalate consequential recovery unresolved after Sol, or consequential recovery at three failures or 20 stalled minutes, to Astra when authorized. A decisive local check can settle the choice first.

Follow the [blocking recovery gate](../SKILL.md) before broad execution.

After two consecutive failures with the same cause, or two expensive cycles without material new evidence, stop repeating the broad operation. Identify the blocked prerequisite and run a smaller experiment that separates causes. Record the changed approach and expected evidence. If the prerequisite remains unavailable, continue independent work and report the affected claim as unverified. Consult only if a material decision remains after local diagnosis.

Track elapsed wall time to independently accepted outcomes where timing is available. Record full builds or renders, retries, blocked time and worker waits with a shared clock. Count overlapping intervals once in elapsed time and keep per-kind totals separate. Unknown token usage or cost stays unknown. Use task-specific budgets to reconsider the approach when time is at risk. Do not omit required final validation to meet a budget.

When the budget is exhausted or at risk, replan the next slice around a cheaper faithful check, a prerequisite or independent work. Keep required final checks open. If the budget prevents them, report the constraint and leave acceptance unverified.

The optional timing helper (`../scripts/verification_loop.py`) accepts an array of intervals through `summarize` on stdin. Its wall span includes gaps, while active union excludes them. For a speed claim, compare matched tasks and configurations, include failures and false successes, and report accepted-task success plus median and tail time to acceptance. Offline replays establish policy behavior only.

Separate a wrong diagnosis from a failed implementation. Check whether the patch actually applied the proposed change within scope and parses. Fix a known syntax or scope error locally. If the cause remains disputed and the consultation is available, send the smallest failing input, expected and actual results, last passing behavior and competing explanations. Ask for one experiment with a prediction for each cause. Run it, then retest the original failure and the behavior that must survive.

Check stop requests, permissions and the original acceptance criteria first. If every condition is verified, report and finish immediately. Honor a user pause across the task. If an upload is forbidden, skip that upload and continue permitted local checks. If the next useful check is known, do it without a hint.

## Resume safely

On a user pause, stop immediately. Otherwise reconstruct the active goal from the request and subsequent changes. Read Mission, Focus and Return to in scratch, reconstructing missing lines from the request and evidence. Recheck the last result and test the parent outcome before resuming a detour. A successful preflight or accepted handoff closes only that step. Continue the highest-priority actionable outcome.

Example handoff for an optional journal. Use the same task ID and check all consultation markers beside scratch. Run `amp task show JOURNAL`. If the allowance is reserved, a replacement export is at version 2 and advice to reopen it is pending, reopen the replacement locally. Append `act` for the advice ID then `observe` for the actual version 2 result. Check `next` again. Only a ready final review can spend the reservation. Run `amp task --help` for all numbered examples.

A changed or contradicted fact needs a fresh rejection or block if it still applies. If `next.verify_review` reappears after changes, recheck the same advice locally before confirming it. A missing result after intent means diagnose locally.

Check the owner, last verified progress and dependencies. Continue healthy jobs. Reconcile existing jobs, receipts and artifacts before redispatching. When external capacity is unavailable, preserve work and continue independent authorized checks.

Apply the shared recovery gate. If the next action is unclear, include the objective, owner, elapsed time, failed assumption, remaining acceptance criteria and dependencies in the shared consultation. Request one action with an observable pass condition. Verify the result and resume the original task. A preflight satisfies only its own prerequisite. Do not schedule reminders or repeated calls.

When measuring recovery compare independently accepted work units. Record elapsed time, stall-to-evidence time, evidence-free timeouts, rework and external blocked time. A fixed duration or call count alone cannot establish a stall or a speedup.

## Offline example

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Objective: Determine why the cursor remains invisible.\nProposed approach: Inspect cursor position and status without changing the display.\nUnresolved question: Which observation distinguishes stale status from an off-screen cursor?",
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
