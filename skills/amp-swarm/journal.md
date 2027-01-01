# AMP Swarm journal

Use this journal for every delegation. Replace PROJECT_DIR with an existing private directory. Use the parent outcome ID (here `fix`) as the task ID. Run reads after initialization. Only an authorized host can launch workers or deliver messages.

```powershell
amp swarm org PROJECT_DIR
amp swarm leases PROJECT_DIR
amp swarm status PROJECT_DIR
amp swarm tasks PROJECT_DIR
'{"actor":"lead"}' | amp swarm inbox PROJECT_DIR -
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
'{"request_id":"task","actor":"lead","id":"fix","team":"eng","goal":"Fix retry","scope":"retry module","checks":["Retry succeeds"],"deps":[],"budget":5}' | amp swarm task PROJECT_DIR -
'{"request_id":"worker","actor":"lead","id":"engineer","role":"Engineer","team":"eng","host":"codex","thread":"WORKER_THREAD","model":"luna-medium"}' | amp swarm agent PROJECT_DIR -
'{"request_id":"assign","actor":"lead","task":"fix","owner":"engineer","revision":1}' | amp swarm assign PROJECT_DIR -
```

Create the task before launch. Check existing host threads and assignments on resume. Launch idle if supported, then bind and assign before sending work. If launch includes the prompt, include its intent in the task first and reconcile that launch without a second send.

Send directly to the named agent. Record message intent before the authorized
host send, then record observed delivery and recipient acknowledgment. A
journal write does not send a host message. Reconcile uncertain delivery before
retrying. The sender retains responsibility until acknowledgment. Replace DELIVERY_TURN with the observed host turn, match the exact message and thread, and use the actual acknowledgment.

```powershell
'{"request_id":"msg-1","actor":"lead","id":"fix-1","to":"engineer","body":"Use $amp and its Rust CLI for every task. Fix retry at revision 1 and report test evidence."}' | amp swarm message PROJECT_DIR -
'{"request_id":"sent-1","actor":"lead","id":"fix-1","status":"sent","observation":{"message_id":"fix-1","recipient":"engineer","body":"Use $amp and its Rust CLI for every task. Fix retry at revision 1 and report test evidence.","host":"codex","thread":"WORKER_THREAD","turn":"DELIVERY_TURN"}}' | amp swarm delivery PROJECT_DIR -
'{"request_id":"ack-1","actor":"engineer","id":"fix-1","observation":{"message_id":"fix-1","recipient":"engineer","body":"Use $amp and its Rust CLI for every task. Fix retry at revision 1 and report test evidence.","host":"codex","thread":"WORKER_THREAD","turn":"DELIVERY_TURN"},"acknowledgment":"Engineer confirmed receipt of fix-1"}' | amp swarm ack PROJECT_DIR -
```

Escalate unresolved issues to the agent's home lead. Leads send cross-team
conflicts to the Orchestrator. The Orchestrator decides priorities within the
grant. Verify current-revision evidence independently and route the result to
the requester and supervisor. Keep healthy workers running.

After the worker returns, submit its actual evidence. Only record a pass after independently repeating the check on the same revision.

```powershell
'{"request_id":"submit","actor":"engineer","task":"fix","revision":1,"evidence":["Retry test passed"]}' | amp swarm submit PROJECT_DIR -
'{"request_id":"verify","actor":"lead","task":"fix","revision":1,"passed":true,"evidence":["Lead repeated retry test"]}' | amp swarm verify PROJECT_DIR -
amp swarm tasks PROJECT_DIR
```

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
