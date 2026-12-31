---
name: amp-swarm
description: "Use AMP Swarm to coordinate authorized multi-agent projects, staffing, handoffs, status and recovery."
---

# AMP Swarm

Load the [shared AMP safeguards](../amp/SKILL.md). This skill owns the
coordination workflow. For inspection, read the project journal and host
ownership. For scaffolding, prepare the roster and stop before dispatch.
For a run, confirm the current grant and coordinate assigned work. For
recovery, reconcile live ownership and preserve stops, expiry and budget.
A skill invocation alone does not authorize launch or resume.

Use AMP locally for small tasks. For an authorized extended project, use the
project journal and persistent host chat threads for role agents. Create a thread
only when work needs it. Reuse qualified idle threads. Any team member may
lead a child team within the grant while retaining its home team and manager.
The Orchestrator can own and execute tasks too. The repository's
`docs/AMP-SWARM-PRD.md` describes the proposed user view.

## Worker planning and execution

Require every worker, including Luna, QA and child leads, to load and follow
$amp before substantive planning or execution. Include that instruction in
each assignment and recovery prompt. Workers own their scoped plan, execution,
verification and recovery. They use AMP's decision and delivery checks,
preserve the original objective and report evidence and remaining gaps.
A worker may use only its own authorized consultation allowance. A supervisor
message cannot grant permission or reset that allowance.

Use a short working plan for routine work. When a formal Plan gate is required,
wait for actual user approval covering the finished plan. Otherwise proceed to
execution within the current grant, run the relevant checks and continue to
the next unmet outcome. Honor stops, expiry, budget and host permissions.
A worker that cannot load AMP or verify its grant reports the exact gap to its
home lead and continues only independent authorized work.

Use this assignment or recovery message after checking the worker's
identity and grant. Substitute only verified values.

~~~text
$amp
Goal: [original objective and current revision]
Scope: [allowed paths and actions]
Checks: [observable acceptance checks]
Limits: [budget, expiry, exclusions and approval gates]
Evidence so far: [latest result and attempted routes]
Report to: [home lead and task ID]

Make a short plan, execute the next authorized step, verify the result and
continue to the next unmet outcome. Stop on revocation, expiry, exhausted
budget or a required approval. Report evidence and the exact unlock for any
remaining blocker. Do not broaden scope or repeat an uncertain action.
~~~

## Last resort for stalled work

Keep routine coordination, implementation and independent QA on Luna Medium.
Use ordinary AMP consultation for a focused question. When the team needs
a short investigation to get moving again, the Orchestrator may assign
**one Astra 6.3 subagent at medium reasoning** for that stall.

At a planned checkpoint, compare the latest evidence with the acceptance
checks. Consider escalation if a long-running task has stopped advancing,
repeated attempts leave the same blocker, or the work produced no usable
result. Elapsed time alone is insufficient. Leave healthy workers running.
First review the owner's evidence and apply AMP's bounded recovery rule.
Escalate only if a specific unanswered question could change the next action.

Confirm the grant covers the model, work and cost. Use a free slot within
the four-thread project limit, including the lead and nested workers.
Reuse a qualified idle agent where possible. If the model, slot or budget
is unavailable, report the gap and continue independent authorized work.
Keep existing retry and consultation limits. A heartbeat cannot launch this
assignment.

Give the advisor the task ID, original goal, failed check, last good result,
attempted approaches and evidence paths. Require `$amp` and a linked plan.
Set a time or spend limit before dispatch. Assign one concrete job, such as
comparing a failing trace with a passing control. No delegation or takeover.

At the limit or once the question is answered, the advisor returns the
finding, evidence, what to stop repeating, and the next action with a
proposed owner and observable success check. If inconclusive, identify the
missing evidence. End the assignment. The Orchestrator decides what to
change, updates the plan and routes work back to the team for execution
and independent QA. Do not automatically launch another advisor.

## Scoped heartbeat setup

For scheduled supervision, follow [the scoped heartbeat setup and verification](references/heartbeat.md).
Use the full AMP Watch policy. Workers load AMP in their own turns, while
heartbeat operations remain limited to authorized thread reads and sends.

## Start and inspect

Confirm the user's scope, permitted actions, models, staffing, budget and
expiry. An explicit Swarm run request authorizes launch and resume within the
current grant without another approval prompt. Record the grant in the project
journal. Ask before expanding it or when the host requires confirmation.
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
The Orchestrator manages root leads. Each lead manages its team's members.
A child lead retains its home manager. Team parent links show the hierarchy.
The management lease is separate from worker leases. Reads leave the journal
sequence unchanged. Use `amp help swarm` for supported operations.

## Coordinate

Initialize a project only with the authorized grant. Register the Orchestrator,
teams and needed agents with stable IDs and verified host/thread IDs. Create
tasks with scope, checks, dependencies and budget. Assign one owner and a
current revision. Use `if_sequence` on writes to reject stale decisions.
Keep request IDs stable when retrying an uncertain local write. Scope strings
are labels checked for equality by the ledger. Before parallel edits, resolve
actual workspace paths on the host and check overlap, including relative paths,
case rules, junctions and aliases. Serialize work if overlap is uncertain.

For example, in a disposable project with an approved grant, initialize and
register a lead and worker. Substitute actual verified IDs, models and grant limits.
The root defaults to local/orchestrator when identity fields are omitted. For an
existing default root, use the one-time bind operation with the actual host
identity after checking it. Binding never changes a previously bound identity.

```powershell
'{"request_id":"init","project":"demo","orchestrator":"orch","host":"codex","thread":"ORCHESTRATOR_THREAD","model":"luna-medium","grant":{"actions":["*"],"models":["luna-medium"],"max_agents":4,"budget":10}}' | amp swarm init PROJECT_DIR -
'{"request_id":"team","actor":"orch","id":"eng","lead":"lead"}' | amp swarm team PROJECT_DIR -
'{"request_id":"lead","actor":"orch","id":"lead","role":"Engineering Lead","team":"eng","host":"codex","thread":"LEAD_THREAD","model":"luna-medium"}' | amp swarm agent PROJECT_DIR -
'{"request_id":"worker","actor":"lead","id":"engineer","role":"Engineer","team":"eng","host":"codex","thread":"WORKER_THREAD","model":"luna-medium"}' | amp swarm agent PROJECT_DIR -
'{"request_id":"qa","actor":"lead","id":"qa","role":"QA Engineer","team":"eng","host":"codex","thread":"QA_THREAD","model":"luna-medium"}' | amp swarm agent PROJECT_DIR -
'{"request_id":"task","actor":"lead","id":"fix","team":"eng","goal":"Fix retry","scope":"retry module","checks":["Retry succeeds"],"deps":[],"budget":5}' | amp swarm task PROJECT_DIR -
'{"request_id":"assign","actor":"lead","task":"fix","owner":"engineer","revision":1}' | amp swarm assign PROJECT_DIR -
```

For an existing journal whose root has the default local identity, bind it once:

```powershell
'{"request_id":"bind-root","actor":"orch","host":"codex","thread":"ORCHESTRATOR_THREAD","model":"luna-medium"}' | amp swarm bind PROJECT_DIR -
```

Use the active management run token when one is held. The host must verify the
thread, model and permissions before binding. Binding records supplied identity
and cannot verify host access or change an already bound root. Binding a default root does not expand the grant.

Send directly to the named agent. Record message intent before the authorized
host send, then record observed delivery and recipient acknowledgment. A
journal write does not send a host message. Read back the recipient thread and
match the exact message ID and body. Record its host, thread and observed turn.
If the host omits incoming prompts, use the recipient's actual reply only
when it confirms the exact ID and exact body content or a SHA256
computed from the exact message body. A generic task revision is insufficient.
Bind the reply to the verified recipient host and thread. Record the original
send turn in the observation when it is attributable to this message, and
the separate reply turn in `acknowledgment`. Use the original body from the
journal only after matching it to the reply. If the original send turn cannot
be attributed, keep delivery uncertain and retain the reply as evidence.
An authorized proxy records its own actor and cites the observed reply source.
If distinct messages return the same turn ID, inspect the thread for both
messages. Keep delivery uncertain until each has a distinct matching readback.
An ID or turn alone, mismatched content or a repeated turn cannot establish
delivery. Never infer a reply or resend an ambiguous message.
Never resend an ambiguous send. The sender retains responsibility until acknowledgment.
A host send may queue behind an active turn or return that same turn ID for
several prompts. Treat that result as a send attempt, not proof of receipt.
At the next natural safe point, a recipient with journal access can read
`amp swarm inbox PROJECT_DIR -` with `{"actor":"YOUR_AGENT_ID"}` on stdin
and inspect each pending or uncertain message. Check the exact ID, body, sender, current task revision
and grant before acting. A journal read establishes access to the intent,
not host delivery or a wakeup. Do not interrupt healthy work to force a read.

The recipient should reply with the exact ID and distinguishing content or
body hash. Record only evidence actually observed, including the proxy actor
when applicable. If a distinct attributable host send turn is available,
record delivery and acknowledgment using the correlation above. If the host
cannot attribute a send turn, keep delivery uncertain and retain the
recipient's journal-read/reply evidence separately. Do not invent a turn or
mark the message delivered. If the recipient cannot read the journal or wake
up, report the host limitation to the home manager once. No automatic
wakeup or duplicate send is implied. Continue independent authorized work.
The CLI checks supplied correlations and records claims. It cannot inspect the host.

```powershell
'{"request_id":"msg-1","actor":"engineer","id":"review-1","to":"qa","body":"Check the retry test and report evidence."}' | amp swarm message PROJECT_DIR -
'{"request_id":"sent-1","actor":"engineer","id":"review-1","status":"sent","observation":{"message_id":"review-1","recipient":"qa","body":"Check the retry test and report evidence.","host":"codex","thread":"QA_THREAD","turn":"MESSAGE_TURN"}}' | amp swarm delivery PROJECT_DIR -
'{"request_id":"ack-1","actor":"qa","id":"review-1","observation":{"message_id":"review-1","recipient":"qa","body":"Check the retry test and report evidence.","host":"codex","thread":"QA_THREAD","turn":"MESSAGE_TURN"},"acknowledgment":"QA reply in ACK_TURN"}' | amp swarm ack PROJECT_DIR -
```

Escalate unresolved issues to the agent's home lead. Leads send cross-team
conflicts to the Orchestrator. The Orchestrator decides priorities within the
grant. Verify current-revision evidence independently and route the result to
the requester and supervisor. Keep healthy workers running.

## Recursive teams

A registered member can create a child team under its home team and lead it.
A parent manager can also designate a member of that team as child lead.
Keep the lead's existing agent ID and thread. Register new child members in
their child team. Never register the same host thread twice. Team parents must
already exist and cannot be changed into a cycle.

```powershell
'{"request_id":"child","actor":"engineer","id":"investigation","lead":"engineer","parent":"eng"}' | amp swarm team PROJECT_DIR -
'{"request_id":"child-member","actor":"engineer","id":"analyst","role":"Analyst","team":"investigation","host":"codex","thread":"ANALYST_THREAD","model":"luna-medium"}' | amp swarm agent PROJECT_DIR -
```

Use actual registered IDs and verified thread identities. A child lead can
own work in the child team and route verified results to its parent lead.
A child reviewer routes results to the child lead. Send questions directly to
peers and escalate unresolved issues to the home manager. The Orchestrator can
assign work to itself and obtain independent review. For a separately
authorized project, use the host's direct messaging capability only within
both grants. Record a local receipt reference without registering outsiders
as local team members.

## Dispatch through the host

The CLI records state and does not create threads or send host messages. Inspect
the available host tools for thread listing, reading, creation and messaging.
Read the exact project thread and verify its identity, current task and model.
Reuse a healthy qualified thread. Create a role thread only when work is ready
and the host permits it. Record its returned host and thread ID with `agent`.
If the host cannot create or message that thread, report the capability gap and
continue independent authorized work.

For each task revision, the home manager is the sole dispatch sender. The
Orchestrator coordinates with that manager instead of sending the same task
to the worker. If responsibility must move, explicitly agree the transfer
and reconcile the prior sender's intent and host readback first. A changed
task owner or an expired lease alone does not prove the old send stopped.

Use one stable message ID for the task and revision, such as
`dispatch/<task>/r<revision>`, and record the intent with `if_sequence`
from the current journal read. Only the writer of a newly committed intent may send. A duplicate receipt
confirms the prior write and does not authorize another send. On a stale
sequence or duplicate ID, reread the task, owner and existing intent. Check the owner and revision again before sending. A pending intent
after interruption is not proof of no send. Hold an ambiguous send until
attributable host readback settles it. A journal claim cannot make the
external send atomic or guarantee exactly-once delivery. Only confirmed
non-delivery permits an authorized retry.

Read `tasks` and `context` for dependencies, revision and owner. Record
`assign` with the next revision before sending the task to the verified thread
through the host messaging tool. Include $amp, scope, checks, budget, revision and
the manager to contact. Read the thread to confirm receipt. If an authorized proxy records a receipt,
record the proxy as `actor`, retain the recipient's exact message observation,
and cite the recipient's actual acknowledgment in `acknowledgment`. Only the
recipient, its home lead, or the Orchestrator may record acknowledgment.
Never impersonate the recipient. A caller-supplied actor field alone proves
no host delivery.
Record peer or
manager messages with `message`, send them through the host, then record
`delivery` and `ack` from the observed recipient. Read back uncertain sends
before any retry. Reuse the same request ID and payload for an uncertain local
write. A successful write with `registry_warning` is already committed.
Repair the index before further writes and do not resend the host message.

Withdraw an obsolete intent only after confirming it was never sent, or that
delivery definitively failed. The sender or Orchestrator may record
`delivery` with `status: withdrawn` and a reason under the existing delivery
grant. User notifications, including stop and direction changes, cannot be
withdrawn. This records a local decision without contacting the host. The intent
remains in history and reports but leaves the inbox and pending list.
An unacknowledged required result still appears in `missing_handoffs`; create
a new linked message if it still needs delivery. Never withdraw sent or
uncertain messages. If a send might have occurred, reconcile host readback
first and retain uncertainty until the outcome is known.

```powershell
'{"request_id":"withdraw-1","actor":"engineer","id":"obsolete-1","status":"withdrawn","reason":"Superseded before host send"}' | amp swarm delivery PROJECT_DIR -
```

On return, inspect actual behavioral evidence for the assigned revision and
artifact. Run the acceptance checks or inspect their bound results. Record
`submit` and independent `verify` only after the checks pass. A literal in a
file or a worker's claim alone does not establish behavior. The CLI records
caller-supplied evidence and cannot validate the host artifact. Route the result
to the required recipient and obtain acknowledgment. Compare revisions,
blockers, dependencies, leases and pending deliveries on each check. Select the
next ready task while unrelated blocked work waits.
An explicit host permission requirement still applies to host operations.

When child evidence is ready, the manager checks the current revision.
Route it to QA only when independent QA is required and has not already
completed or been sent. When current QA has passed, perform the assigned
manager verification and route the result to the requester. Check the exact
recipient receipt and record it with its provenance. If delivery is pending
or ambiguous, inspect host readback before any send. Continue to the next
authorized action when the check passes.
Report a real blocker once and keep independent work moving within the grant.
Honor stops and host permissions before acting.
Repeated reports that work is ready do not complete verification or routing.

## Reconcile repeated blocked routing

Apply the recovery rule in [AMP](../amp/SKILL.md), under “Zoom in and out
without losing the mission”, to successful manager turns too. After two
equivalent turns leave the same
task, revision and receipt unchanged without new evidence, stop repeating
the method. Check the original acceptance condition and shared cause. Name a
distinct check, its predicted result and a healthy control, or reframe the
next authorized action. Record the evidence and next owner. Escalate once
only for genuinely missing authority or input. Continue healthy work within
the grant and honor stops. An ambiguous send remains uncertain until readback
settles it. Never resend it to create apparent progress.

For a repeated manager blocker, read the current task and revision, owner,
dependencies and host recipient thread. Only mark an eligible assigned task
blocked when you own it and can name its blocker. Do not change another
worker's task or treat a live lease as progress.

Match the exact message ID and body in the recipient's host thread, or use
the distinguishing reply fallback above, before recording delivery.
Record acknowledgment only from the recipient's actual
reply. An authorized home lead or Orchestrator may record that observed reply
as the proxy actor. Never impersonate the recipient. If readback or the reply
is missing, retain pending or uncertain state and do not resend an ambiguous
message. The journal records supplied evidence and cannot inspect host chat.

Route the unresolved issue once to the home lead with the missing capability,
current task revision and the next actionable check. If you are the lead,
escalate a cross-team conflict to the Orchestrator. Suppress the same escalation
until evidence, ownership or the required action changes. Continue independent
ready work within the grant. Respect host permissions, user stops, revocation
and budget limits. Stop the affected action if authorization or ownership is
uncertain.

Check both cases before claiming recovery

- A matching recipient reply permits a truthful authorized proxy receipt.
  A sent message without a reply remains sent and awaiting acknowledgment.
- A missing thread or mismatched body prevents acknowledgment and resend.
  Report the capability gap once, then select independent ready work if any.
  A repeated turn with unchanged evidence creates no new escalation.

## Report in the Orchestrator's thread

Each Orchestrator reports to the user in its own project thread. On a material
change, give one short project brief and 2-4 concise, attributed role bullets.
Link roles to their accessible host threads or evidence. State what changed,
the blocker and the next owner or step when relevant. Include the Orchestrator's
own work and surface active nested teams under their responsible lead. Label
relayed updates as relays and name their source. Never present a relay as a
native post or infer delivery from a journal entry. If a link or status is
unavailable, say so. Keep raw JSON, logs and private reasoning out of the brief.
A2A and tool messages retain their required formats.

Example

The retry fix is ready for review. The nested investigation remains blocked
on a fixture.

- Engineer (`codex://threads/ENGINEER_THREAD_ID`) - Submitted the retry fix for QA.
- QA (`codex://threads/QA_THREAD_ID`) - Reviewing the current revision next.
- Engineering Lead (`codex://threads/LEAD_THREAD_ID`) (relay from Analyst (`codex://threads/ANALYST_THREAD_ID`)) - Waiting for
  the fixture; the lead will request it from the owner.

Verify the brief against current task revisions, host readback and available
receipts. Confirm links and attribution, distinguish pending acknowledgment
from verified work, and omit unchanged heartbeat noise. If host readback is
unavailable, label the update unknown or reported. Keep structured evidence
available separately for authorized inspection.

## Leases and interruptions

Workers record `tick` on observed progress before their 30-minute lease expires.
An expired worker cannot reactivate itself. After checking the host thread and
assignment, the home lead or Orchestrator may record `renew` for that agent.
An expired lease alone does not prove a host turn stopped. Check ownership
before reassignment. Retire agents only after work and handoffs are resolved.

For management runs, use `begin` with a unique run ID and pass `run` on
Orchestrator writes. Recheck the 900-second lease and use `end` with the same
ID. After expiry, acquire a fresh run before writing. Stop on revoked or
expired grants, exhausted budget, user stops or uncertain host actions.
Check `amp swarm status PROJECT_DIR` before acting. At project grant expiry,
stop writes and dispatch under that grant. Report impending expiry once with
the pending work and the exact authorization needed. Expiry does not delete a
separately authorized read-only Watch. Preserve its roster and checkpoint
while its own consent remains valid. Honor user stops, revocation and Watch
consent expiry. Resume writes only after a real user authorizes a scoped new
grant. Keep a separate sanitized user-authorization receipt keyed to the
grant request_id, with the user turn reference and authorized scope. Do not
add fields to the grant event or copy private messages or secrets. A new grant
clears the old management lease, so begin a fresh run before writing.
Continue independent authorized work where safe.

Consult when a consequential coordination decision survives local checks.
Skip advice when the grant, assignment revision or receipt settles it.
Use a sanitized packet such as

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Objective: Determine worker health.\nProposed approach: Compare the lease with host turn status.\nUnresolved question: Which check distinguishes an expired worker from a healthy host turn?",
  "evidence": ["A lease can expire while the host turn is still running."],
  "constraints": ["Use read-only status checks."],
  "payload": {}
}
```

## Read actionable journal status

`amp swarm attention PROJECT_DIR` lists stale assigned tasks, blockers,
reviews, missing task-linked result handoffs and unacknowledged messages.
Each item names the recorded responsible actor, revision or message ID where
available, evidence and a suggested next check. A task is stale after 1,800
seconds without a task update. An agent tick does not reset this timer.
An acknowledged unlinked message cannot close a required task handoff.

This view reads journal claims. It cannot establish host ownership, execution,
delivery or permissions. Inspect actual host readback before acting, and never
resend an ambiguous message. Expired or revoked grants allow inspection only.
The view does not renew grants, wake workers or change the journal.

Linked messages also show their task relationship in `message_lifecycle`.
Older revisions or verification epochs are superseded. A current required
handoff remains current even when the task is verified. Unlinked messages
remain unknown regardless of their names or text. Delivery status stays
separate from task relationship. Superseded intents remain visible until
resolved, and the view never withdraws, sends or acknowledges anything.


## Scaffold a team

Prepare the roster and ownership within the grant. Leave everyone idle.
Wait for a separate run request before dispatch, implementation or testing.
Do not send assignments or request acknowledgments during setup.

1. Inspect the plan, grant, journal and host threads. Reuse qualified threads
   and register only verified host identities within the budget.
2. Name the current thread AMP Swarm — Orchestrator and make it the root
   team lead by default. If leadership is explicitly separate, name the lead
   AMP Swarm — Lead. Update titles when roles change and report protected titles.
3. Add Engineer for implementation and Researcher for investigation and
   recommendations when warranted. Use QA as the role name and AMP Swarm — QA as its thread title. Keep QA independent of implementation.
4. Record one owner per planned task, dependencies and acceptance checks.
   Report team links, ownership and missing permissions, then stop.

To transfer an existing root team to the orchestrator, use the team operation
with the current team id, the orchestrator as actor and lead, the observed
lead as `previous_lead` and the journal sequence as `if_sequence`. Recheck
ownership if the journal changed.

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
