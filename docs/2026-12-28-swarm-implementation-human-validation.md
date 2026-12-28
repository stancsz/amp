# Swarm implementation human validation

## Question

Can an explicitly invoked Swarm continue across independently verified milestones,
return every worker result to the Orchestrator, and safely adopt and archive
eligible old team threads without affecting active teams or unrelated sessions?

## Steps

1. In a disposable Git project, record the initial workspace revision, project
   ownership registry and thread inventory. Include an unrelated user thread,
   an active team and an inactive prior team's undelivered result.
2. Explicitly invoke the Swarm with a goal requiring at least two milestones
   and independent checks. Record assignment times, ownership, result receipts
   and the Orchestrator's next assignment. Confirm independent tasks can run
   concurrently and blocked tasks do not prevent unrelated work.
3. Observe two 60-second supervision cycles. Interrupt the supervisor
   unexpectedly and confirm recovery stays within the original authorization.
   Stop it explicitly, observe one further cycle and confirm it does not restart.
4. Inspect the old team's handoff receipt and compare the archive inventory
   before and after. Interrupt an archive after its intent is saved and
   reconcile the actual host state before replaying it. Verify active teams,
   user conversations and other projects remain untouched.
5. Verify the final workspace against the original goal and recorded checks.
   Record the task version, dispatch times, receipts, owner IDs, inventories
   and process timeline in private evidence.

## Success criteria

All requested milestones have current passing evidence. Each worker returned
its result before ending, and the Orchestrator received it. No healthy worker
was preempted. Stop, expiry and budget limits prevent further dispatch.
Only explicitly owned inactive threads with confirmed handoff are archived.
Replay neither duplicates a send nor archives an unrelated thread.

## Observations

Offline targeted tests exercise ownership rejection, receipt gating, interrupted
archive and reconciliation. The first live literal CLI invocation launched
parallel Engineer turns. Windows workspace-write failed with a Core process
identity error and the run was stopped cooperatively. Full-access live retry
remains to be verified.
The standalone Windows read-only sandbox also returned the same Core process
identity error without inference. QA command execution in that sandbox is
therefore unverified on this host.

An isolated non-inference archive drill created three empty test threads,
recorded a local receipt, archived them and verified the archive inventory.
All three were restored and their local rollout paths verified. Empty restored
threads were absent from the list index, so the adapter checks the local
rollout location when necessary. Evidence is in the private task folder
`archive-drill/`. This drill used a local receipt, not a live Orchestrator
handoff. No unrelated threads were modified.

## Untested assumptions

End-to-end delivery to an Orchestrator, effective full-access worker behavior,
and external supervisor recovery across real 60-second cycles require an
authorized isolated live exercise. Keep live evidence private and distinguish
it from simulated tests.
