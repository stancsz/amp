# AMP Swarm team scaffolding

When a user asks `$amp-swarm scaffold a team for this plan`, AMP should understand the work, select an appropriate team and give each agent a clear responsibility. Teams should remain understandable and recoverable during long missions.

## In scope

- Read the supplied plan, relevant project guidance and existing coordination state.
- Select roles from deliverables and review needs. Reuse healthy, qualified threads where possible.
- Create and register threads within the authorized scope and host permissions.
- Deliver self-contained assignments and show the team, ownership and any blockers.
- Preserve task context, revisions and evidence for handoffs and recovery.

## Proposed experience

A feature with independent implementation and review needs may use a working lead, engineer and reviewer. A small task can stay with the lead. Add specialists only when independent work justifies them.

The lead selects the smallest useful team, checks authority and host capabilities, and creates or reuses the threads. Each agent receives the goal, scope, acceptance checks, dependencies, manager, reporting route and current task revision. The response links to actual threads and identifies incomplete setup.

```text
Plan and project guidance
  -> lead selects roles and checks authority
  -> host creates or reuses threads
  -> journal records identities and assignments
  -> agents receive and acknowledge their work
```

Host operations and journal writes can fail separately. Record and reconcile partial setup before retrying.

Authorized scaffolding also creates or reuses a local recurring heartbeat for
the actual Orchestrator thread, every 5 minutes by default. Use the host's
thread-targeted heartbeat, with the verified thread ID and schedule readback. The heartbeat carries the scaffold phase
and checks setup and acknowledgments only. Once ready, it waits for a separate
scoped user run request. Acknowledgments and timer ticks never authorize work.
Record authorization before changing the heartbeat to run phase. Verify the thread
identity and schedule readback, including enabled state, interval and target.
Record the schedule ID. Reuse an existing matching schedule. Disable only the
project's schedule at stop or completion and verify cleanup. If targeting or
readback is unsupported or uncertain, report incomplete setup and reconcile
before retrying. A configured schedule does not prove a run occurred.

## Proposed design

### Skill and playbook

Keep the alias short. Put task interpretation, role selection and host coordination in the Swarm playbook. The lead owns team sizing and coordination. A preview can show proposed roles and assignments without creating threads or writing a journal.

### Rust core

Reuse existing team, agent, task, assignment and message records. Preserve request IDs, conditional writes, ownership, grant limits, stops and revision checks. Add fields or operations only if a concrete recovery or ownership test exposes a gap.

The host creates threads, verifies identities, sends messages and checks artifacts. Journal records cannot prove host delivery. Keep uncertain sends visible and reconcile actual receipts before retrying.

### Recovery and authority

Read the current assignment and check host ownership before resuming or reassigning. An expired lease cannot prove a worker stopped. Preserve healthy workers and report the exact unlock for missing permissions or incomplete setup. Do not silently expand budgets, models or scope.

### Scaffolding stops before implementation

The user chose to prepare the team first. Scaffolding creates or reuses authorized threads, registers roles and delivers responsibilities for acknowledgment. Workers wait for a separate run request before implementing tasks. Make that boundary explicit in each assignment and in the journal context.

## Open questions

No open questions remain for the proposed scope.

## Implementation steps

1. Map the current skill, CLI records and host tools to a feature plan and a small task.
2. Update the playbook with role selection, assignment contents, registration and recovery. Verify alias links and installation migration.
3. Add Rust behavior only for demonstrated gaps. Test replay, identity binding, revision fencing and idempotent retries.
4. Test disposable scenarios for existing teams, insufficient capacity, missing permissions, interrupted setup, duplicate dispatch and expired ownership.
5. Independently review the skill and CLI behavior and run offline checks. A live host pilot requires scoped authorization.

## Acceptance checks

- A feature plan produces proportionate roles with one accountable owner per task and independent review where needed.
- Small tasks avoid unnecessary team creation.
- After scaffolding, agents have acknowledged their responsibilities and remain ready without starting implementation until a separate run request.
- Each agent can recover its current goal, scope, checks and manager after restart.
- Missing authority prevents affected actions. Partial setup and uncertain delivery remain visible without duplicate threads or messages.
- The heartbeat targets the verified Orchestrator thread at a default five-minute interval, with duplicate prevention and verified cleanup.
- Tests distinguish modeled host behavior from observed live delivery.

## Out of scope

- A new autonomous scheduler or general role framework. Use supported host scheduling.
- Automatic grant renewal, forced wakeups or blind resends.
- SQLite removal. Evaluate compatibility and performance separately.

## Implementation evidence

The working checkout has an older Swarm guide than release `66a32da`.
The local draft adds scaffolding guidance to that checkout. To preserve the
release's existing dispatch and recovery guidance, the
[release candidate patch](AMP-SWARM-SCAFFOLD-RELEASE.patch) also contains the
scaffolding additions against `66a32da`, including a regression test in local
CI. Apply it only to a clean checkout of that release after checking the patch.
The original checkout and installed skills have not been upgraded to that
release by this work.

The skill records the wait boundary in task context and assignments. The Rust
ledger does not independently enforce a run authorization gate. Live host
delivery and role selection require a separately authorized pilot to verify.

Independent QA applied the candidate to a clean copy of `66a32da`.
`git apply --check`, `git diff --check` and
`python -B tests/local_ci.py` passed on Windows with Rust 1.95.0 MSVC.
The focused tests check the playbook text, link and heartbeat contract. The heartbeat additions were checked separately with `python -B tests/scaffold_playbook.py` and `git diff --check` in a clean release-based checkout. They do not verify live scheduling. Existing Rust tests
cover journal behavior. The test does not prove live host dispatch.

## Evidence

- [Swarm playbook](../skills/amp/references/swarm.md)
- [Rust Swarm implementation](../src/swarm/)
- [Swarm design audit](research/2026-12-28-swarm-design-audit/README.md)
