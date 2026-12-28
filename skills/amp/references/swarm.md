# AMP Swarm

## Scaffold a team

For `$amp-swarm scaffold a team for this plan`, prepare the team and wait
for a separate run request. Scaffolding authorizes coordination setup within
the user's scope, including assignment delivery and acknowledgment. It does
not authorize implementing the assigned tasks.

1. Read the plan and relevant project instructions. Inspect existing Swarm
   state and host threads before choosing roles. For a small task, keep one
   accountable lead. Add an engineer and independent reviewer for a feature
   when their work warrants separate ownership. Add specialists only for
   distinct deliverables. Explain each role and name one owner per task.
2. Check the actual grant, available models, capacity, budget and host
   permissions. A preview may show roles and assignments without creating
   threads or writing a journal. If setup lacks authority, show the proposed
   team and the exact missing permission. Continue independent authorized
   setup without expanding the grant.
3. Reuse healthy qualified threads after verifying their identity and
   ownership. Create only missing authorized threads. Register their actual
   host, thread and model with the existing team and agent operations.
   Never register a guessed identity or duplicate a host thread.
4. Record tasks with scope, checks, dependencies, budget and one owner.
   Assign the current revision. Deliver each responsibility through the
   host with the goal, scope, checks, dependencies, manager, reporting route,
   task revision and an explicit instruction to wait for a separate run
   request before implementation. Require the recipient's acknowledgment.
   Record that waiting boundary in the task context.
5. Show the actual team links, ownership and acknowledgments. Identify
   incomplete setup and missing permissions. Remain ready until the user
   separately requests a run within a current grant. Do not start work merely
   because a responsibility was acknowledged.

Use a short assignment message such as

```text
Role: Engineer | Manager: Engineering Lead | Task: retry-fix, revision 1
Goal: Handle a transient retry failure.
Scope: Retry handling and its tests. Check: Retry succeeds after one failure.
Dependencies: None. Report evidence and blockers to Engineering Lead.
Please acknowledge these responsibilities. Wait for a separate run request
before implementing the task.
```

Use the actual task, manager, checks and revision from the journal. Include
the plan reference and budget when applicable.

Host operations and journal writes can fail separately. On interruption,
inspect the journal and actual host ownership and receipts before continuing
the incomplete step. Preserve request IDs and revisions. Reconcile uncertain
sends without resending or creating replacement threads. An expired lease
does not prove a worker stopped. Report the exact unlock when recovery needs
authority or evidence unavailable to the host.

Use AMP locally for small tasks. For an authorized extended project, use the
project journal and a small set of role threads. Create a thread only when
there is work for it. Reuse qualified idle threads. A role can help another
team while keeping one home manager.

## Start and inspect

Confirm the user's scope, permitted actions, models, staffing, budget and
expiry. Obtain scoped approval before launching or resuming a Swarm. Record
the grant in the project journal. Do not expand it without user direction.
The CLI records identities supplied by the caller. Verify host thread identity,
model and permissions before sending or acting.

```powershell
amp swarm org PROJECT_DIR
amp swarm leases PROJECT_DIR
amp swarm status PROJECT_DIR
amp swarm tasks PROJECT_DIR
'{"actor":"engineering-lead"}' | amp swarm inbox PROJECT_DIR -
```

The chart shows each agent's role, manager, thread and worker lease status.
The Orchestrator manages team leads. Each lead manages its team's members.
The management lease is separate from worker leases. Reads leave the journal
sequence unchanged. Use `amp help swarm` for supported operations.

## Coordinate

Initialize a project only with the authorized grant. Register the Orchestrator,
teams and needed agents with stable IDs and verified host/thread IDs. Create
tasks with scope, checks, dependencies and budget. Assign one owner and a
current revision. Use `if_sequence` on writes to reject stale decisions.
Keep request IDs stable when retrying an uncertain local write.

For example, in a disposable project with an approved grant, initialize and
register a lead and worker. Substitute actual verified IDs and grant limits.

```powershell
'{"request_id":"init","project":"demo","orchestrator":"orch","grant":{"actions":["*"],"models":["luna-medium"],"max_agents":4,"budget":10}}' | amp swarm init PROJECT_DIR -
'{"request_id":"team","actor":"orch","id":"eng","lead":"lead"}' | amp swarm team PROJECT_DIR -
'{"request_id":"lead","actor":"orch","id":"lead","role":"Engineering Lead","team":"eng","host":"codex","thread":"LEAD_THREAD","model":"luna-medium"}' | amp swarm agent PROJECT_DIR -
'{"request_id":"worker","actor":"lead","id":"engineer","role":"Engineer","team":"eng","host":"codex","thread":"WORKER_THREAD","model":"luna-medium"}' | amp swarm agent PROJECT_DIR -
'{"request_id":"qa","actor":"lead","id":"qa","role":"QA Engineer","team":"eng","host":"codex","thread":"QA_THREAD","model":"luna-medium"}' | amp swarm agent PROJECT_DIR -
'{"request_id":"task","actor":"lead","id":"fix","team":"eng","goal":"Fix retry","scope":"retry module","checks":["Retry succeeds"],"deps":[],"budget":5}' | amp swarm task PROJECT_DIR -
'{"request_id":"assign","actor":"lead","task":"fix","owner":"engineer","revision":1}' | amp swarm assign PROJECT_DIR -
```

Send directly to the named agent. Record message intent before the authorized
host send, then record observed delivery and recipient acknowledgment. A
journal write does not send a host message. Reconcile uncertain delivery before
retrying. The sender retains responsibility until acknowledgment.

```powershell
'{"request_id":"msg-1","actor":"engineer","id":"review-1","to":"qa","body":"Check the retry test and report evidence."}' | amp swarm message PROJECT_DIR -
'{"request_id":"sent-1","actor":"engineer","id":"review-1","status":"sent"}' | amp swarm delivery PROJECT_DIR -
'{"request_id":"ack-1","actor":"qa","id":"review-1"}' | amp swarm ack PROJECT_DIR -
```

Escalate unresolved issues to the agent's home lead. Leads send cross-team
conflicts to the Orchestrator. The Orchestrator decides priorities within the
grant. Verify current-revision evidence independently and route the result to
the requester and supervisor. Keep healthy workers running.

## Leases and recovery

Workers record `tick` on observed progress before their 30-minute lease expires.
An expired worker cannot reactivate itself. After checking the host thread and
assignment, the home lead or Orchestrator may record `renew` for that agent.
An expired lease alone does not prove a host turn stopped. Check ownership
before reassignment. Retire agents only after work and handoffs are resolved.

For management runs, use `begin` with a unique run ID and pass `run` on
Orchestrator writes. Recheck the 900-second lease and use `end` with the same
ID. After expiry, acquire a fresh run before writing. Stop on revoked or
expired grants, exhausted budget, user stops or uncertain host actions.
Continue independent authorized work where safe.

Consult when a consequential coordination decision survives local checks.
Skip advice when the grant, assignment revision or receipt settles it.
Use a sanitized packet such as

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Objective: Determine whether the worker is still active.\nProposed approach: Compare the lease with the host turn and recent evidence.\nUnresolved question: Which check distinguishes an expired worker from a healthy host turn?",
  "payload": {},
  "evidence": [
    "The worker lease expired while the host turn has no confirmed completion."
  ],
  "constraints": [
    "Inspect authorized host evidence before resuming work."
  ]
}
```
