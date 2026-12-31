# AMP Swarm heartbeat

## Scoped heartbeat setup

For recurring thread supervision, use the self-contained AMP Watch policy in
[AMP Watch](../../amp/references/watch.md). Set it up outside the heartbeat in
the intended coordinator. Verify the host's thread-only capabilities and the
user's bounded grant first. Preserve existing schedules and checkpoints unless
the user authorizes a change. A heartbeat never loads skills or runs the CLI.
Workers load AMP in their own project turns.

The following is a copyable scope block to include with the full Watch
heartbeat. Replace every bracketed value with verified data before scheduling.
Use one entry per authorized worker. Reject missing values or ambiguous grants.

~~~text
Coordinator: [host and exact coordinator thread ID]
Interval and policy: [authorized interval], AMP Watch
Worker: [host and exact thread ID]
Objective and revision: [user goal and current revision]
Acceptance: [observable checks]
Grant: [user authorization reference, allowed actions and paths, limits, expiry]
State: [active or paused]
Next check: [current evidence, pending send or next action]

Read only the coordinator and listed authorized threads. Send only to an
active listed worker within the current grant. Recheck user stops, expiry,
scope and pending messages before sending. Require every worker, including
Luna, to load $amp and follow its planning, execution and delivery checks in
the worker's own turn. Request a short plan and execution with evidence.
Wait for explicit user approval at a required formal Plan gate.

Leave healthy, completed, paused and pending work alone. After uncertain
delivery, read back the destination before any retry. Hold ambiguous identity,
authority or results. Stop dispatch on revocation, expiry or exhausted budget.
Report the exact unlock once and continue independent authorized work.
Do not access files, shell, AMP CLI, journals, schedules or other tools during
the heartbeat. Do not expand the roster or grant. Stop the schedule only
through separately authorized setup.
~~~

## Host scheduling example

In the intended coordinator, use the host's authorized scheduling interface
with the full self-contained Watch policy and verified roster. The following
example is a setup request. Replace the placeholders and paste the full policy
from AMP Watch with its coordinator and roster values resolved.

~~~text
Set up one heartbeat in [exact coordinator host and thread ID] every
[authorized interval], ending [authorized expiry]. Use [verified coordinator
model]. Save the complete AMP Watch heartbeat below with this authorized
roster [JSON roster with exact worker IDs, objective revisions, grants,
limits, expiry, states and next checks]. Do not change other schedules.
[Complete resolved AMP Watch heartbeat]
~~~

## Verify before relying on the schedule

1. Read back the schedule through the authorized host interface. Confirm the
   exact coordinator, active state, interval, model, expiry, full policy and
   each roster ID and grant. Reject unresolved placeholders and duplicates.
2. Check that the host supports the required thread-only reads and sends.
   If isolation or model selection cannot be verified, report the limitation.
   Do not activate when mandatory host behavior conflicts with the boundary.
3. Inspect the next completed scheduled turn outside the heartbeat. Confirm
   its coordinator and model, permitted operations, correct destinations and
   that healthy or paused workers were left alone. Verify worker execution
   from its own evidence before claiming progress.
4. On a mismatch, hold affected sends and report the discrepancy. Change or
   stop the schedule only through separately authorized setup. Preserve the
   checkpoint and grants for any authorized recovery.
