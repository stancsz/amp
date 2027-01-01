# AMP Swarm journal

Use these commands for journal-backed projects. The journal records state. Only an authorized host can launch workers or deliver messages.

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
'{"request_id":"qa","actor":"lead","id":"qa","role":"QA","team":"eng","host":"codex","thread":"QA_THREAD","model":"luna-medium"}' | amp swarm agent PROJECT_DIR -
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
