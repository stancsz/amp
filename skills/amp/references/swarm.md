# AMP Swarm

Invoke `$amp swarm` in the project Orchestrator conversation. A role defines expertise, an agent fills that role in a project, and a thread holds the conversation. Give threads professional titles in the form `{job title} - {few sentence summary}`. Keep the stable host and thread ID for routing. A project has one active Swarm by default, with one Orchestrator per Swarm. A second concurrent journal and separate Orchestrator require explicit user approval for that run. Agents must never self-approve a second Swarm under a standing grant. Initialization establishes the Orchestrator identity and registration reserves the Orchestrator and Swarm Orchestrator role names. A project can have several teams with leads, and has one accountable owner per component. A specialist can contribute across teams without acquiring a second home lead. Keep small requests with one agent.

## Establish authority and capabilities

Run setup interactively outside Watch heartbeats. Record the user's standing grant, objectives, project directory, permitted destinations, actions, risk and spending limits, expiry, approved models, staffing ceiling and budget. Obtain explicit permission for peer sends and provisioning where the host requires it. Ask once for the concrete scope and risk limits. No response grants nothing. Direct user instructions and stops take precedence. A lead can approve delegable actions within its team and allocated budget. The Orchestrator handles shared resources and cross-team decisions. Record approver, action, scope and grant reference. Neither can extend the user's grant or satisfy a host's human-only confirmation.

Probe host capabilities without creating threads or sending messages. Inspect the available tool descriptions and use `read_thread` with `includeOutputs=false` on authorized IDs. Verify the exact host and ID, current model and AMP availability, project access and visibility of the latest user instructions. Use `list_threads` for authorized discovery and `read_thread` for relevant details. Check whether `create_thread` accepts the requested project and model and whether the user's grant satisfies its explicit-request requirement. Check `send_message_to_thread` permission separately. Do not treat a tool being listed as proof that an operation is authorized or supported for a particular host. ChatGPT creation and autonomous provisioning are unverified until separately demonstrated. Keep unverified conversations user-directed only.

Check `automation_update` or the available scheduling tool for a standalone project run with workspace access, model selection and the intended cadence. Read back any authorized configuration. A thread heartbeat cannot substitute for a workspace run. Check grant revocation, identity and single-run coordination. If any capability is unavailable, leave that operation disabled, report the gap and use an authorized qualified agent or supported temporary subagent when permitted. Preserve ownership and reporting. No other model is approved by default. Never silently switch models or create duplicate persistent agents.

## Local journal and directory

Run the standalone CLI from the checkout, substituting the actual project path. For a read, omit the JSON argument when the verb needs no input. For writes pass a JSON object with a unique `request_id`, or pipe it on standard input using `-`. The CLI sets the operation from the verb. Keep the same request ID and identical payload when retrying an uncertain local write. A successful journal write confirms recording only, not host execution. Use the journal's read views to check current revisions, grants, dependencies, approvals, capacity and pending deliveries before acting. The binary makes no host calls or inference. Keep secrets and raw transcripts out of records.

For example, from PowerShell:

```powershell
amp help swarm
amp swarm status .
amp swarm agents .
amp swarm tasks .
'{"actor":"engineering-lead"}' | amp swarm inbox . -
'{"actor":"payments-engineer","task":"checkout-fix"}' | amp swarm context . -
'{}' | amp swarm heartbeat . -
'{}' | amp swarm report . -
amp swarm history .
```

These reads require a project directory. Read views include the journal sequence. For management writes use `if_sequence` from the latest read to reject stale decisions. After a rejection reread and reconcile before deciding again. Record the intended external action before sending, then record its observed delivery and acknowledgment separately. An uncertain send stays pending until reconciled. Use `amp swarm VERB PROJECT_DIR -` with JSON on standard input for complex writes. Consult the write schema below. Maintain one project journal per project. Keep historical task journals separate. Store only authorized assignment summaries and evidence references in the workspace. A shared role definition does not transfer authority between projects.

## Journal writes

Every write takes `request_id` and may take `if_sequence`. The following PowerShell examples use illustrative IDs and a disposable existing project directory. Replace the sequence with the latest returned value before each subsequent write. Grant values must come from the user's actual authorization.

```powershell
'{"request_id":"init-1","project":"checkout","orchestrator":"orchestrator","host":"codex","thread":"thread-001","model":"luna-medium","grant":{"actions":["approve","team","agent","task","assign","submit","verify","message","delivery","ack","begin","end","tick","block","stop","resume","outage","reconcile","spend","budget","retire"],"models":["luna-medium"],"max_agents":4,"budget":100}}' | amp swarm init . -
amp swarm status .
'{"request_id":"team-1","actor":"orchestrator","id":"engineering","lead":"engineering-lead"}' | amp swarm team . -
'{"request_id":"agent-1","actor":"orchestrator","id":"engineering-lead","role":"Engineering Lead","team":"engineering","host":"codex","thread":"thread-123","model":"luna-medium"}' | amp swarm agent . -
'{"request_id":"task-1","actor":"engineering-lead","id":"checkout-fix","team":"engineering","goal":"Prevent duplicate charges","scope":"Checkout retry handling","checks":["Retry charges once","Ordinary purchase succeeds"],"deps":[],"budget":20}' | amp swarm task . -
```

Register qualified agents before assigning work. For the example below the lead acts as reviewer. The grant counts the Orchestrator toward the staffing ceiling.

```powershell
'{"request_id":"agent-2","actor":"orchestrator","id":"payments-engineer","role":"Payments Engineer","team":"engineering","host":"codex","thread":"thread-456","model":"luna-medium"}' | amp swarm agent . -
'{"request_id":"assign-1","if_sequence":5,"actor":"engineering-lead","task":"checkout-fix","owner":"payments-engineer","revision":1}' | amp swarm assign . -
```

Read the new state before constructing the next write. Use the current revision plus one for `assign`. Use the exact current revision for `submit`, `verify`, `spend`, `block`, `approve` and `budget`. To route review across teams include the active reviewer ID in `reviewer` on assignment. A reviewer must inspect original evidence. After a dependency changes, blocked children require a fresh assignment once all prerequisites are verified. After reopening verified work, use `budget` to reserve additional capacity within the remaining project grant before spending. The other write verbs are `approve`, `message`, `delivery`, `ack`, `outage`, `reconcile`, `stop`, `resume`, `revoke`, `grant`, `spend`, `block` and `retire`. Include the acting agent ID and current sequence when coordinating decisions. The journal rejects invalid ownership or stale decisions. A journaled message is an intent, and the host send remains a separate authorized action.

Treat this as a trusted local workspace. The CLI records caller-supplied identities. It cannot authenticate the user, verify the model running in another thread, enforce a provider spending limit or deliver a message. Restrict filesystem access and verify each identity and permission through the host. Use one consistent budget unit. Record the Orchestrator host thread ID in `thread` at initialization. The example uses the local alias `luna-medium` for `gpt-6-luna` at medium reasoning with AMP. Verify this mapping before every dispatch.

| Operation | Fields in addition to request_id and actor |
| --- | --- |
| begin, end | run (unique management run ID, same ID for both calls) |
| submit | task, revision, evidence (nonempty list of references) |
| verify | task, revision, passed (boolean), evidence (independent references) |
| message | id, to, body |
| delivery | id, status (sent, uncertain or failed) |
| ack | id, from the recipient |
| block | task, revision, reason |
| spend | task, revision, amount |
| budget | task, revision, budget (new total, within the project grant) |
| approve | id, action, scope (task ID), revision. Include both approve and the requested action in the grant |
| direction | task, current revision, replacement goal and checks, with actor set to user |
| stop, resume | task |
| retire | agent |
| grant | grant (replacement from user) |
| revoke, tick, outage, reconcile | No additional fields |

Pass the last successful check time in Unix seconds as `last_check` to `heartbeat`. Inspect `check_progress` before intervening. Pass the previous delivered `fingerprint` as `since` to `report`. When `changed` is false, skip the update. Keep the fingerprint with the authorized run state. Reconcile uncertain delivery before advancing it.

## Reusable role assignment

Reuse these definitions across projects. Give each agent its own project thread, grant and assignments. Reuse specialist expertise without copying private context. Start with a qualified available agent, then provision a persistent thread if authorized, then use a permitted temporary agent. Check model, AMP, budget and capacity before dispatch. Retire temporary agents after the handoff is acknowledged.

| Role | Responsibility | When needed |
| --- | --- | --- |
| Swarm Orchestrator | User requests, project priorities, grants and cross-team conflicts | Once per Swarm |
| Engineering Lead | Component ownership, staffing and technical delivery | An engineering team has work |
| Quality Lead | Independent coverage and release evidence | Several reviews need coordination |
| Payments Engineer | Checkout behavior and regression fixes | A payment change needs a specialist |
| QA Engineer | Reproduce failures and check the same revision independently | An outcome needs verification |

For example, `QA Engineer - Check checkout retries. Verify a normal purchase still succeeds.` Refresh the summary as assignments change and keep the routing ID stable.

Use this template for each agent, replacing values with current authorized data.

```text
Role: Payments Engineer
Project and thread: {project path}, {host}, {stable thread ID}
Home lead: {Engineering Lead ID}
Goal: {user outcome}
Owned component and revision: {component}, {revision}
Scope and exclusions: {allowed paths and actions}, {limits}
Dependencies: {task IDs and required results}
Acceptance: {reproduction and expected result}, {healthy control}
Evidence: {paths or authorized links}
Grant and budget: {grant reference}, {limits and expiry}
Report to: {lead ID}; notify {reviewer ID} when ready
```

## Assign and collaborate

Start in the project Orchestrator thread. Translate the user's request into one outcome and the smallest independently verifiable tasks. Use `teams`, `agents` and `tasks` to find owners before staffing. For each turn, read the agent's `inbox` and request `context` for the specific task. Check the current revision and the latest authorized user messages. Send only the relevant changes since the previous turn. Use `tick` for liveness. Record `progress` with the owner, task, revision and new evidence. Check active tasks every five minutes. After ten minutes without new evidence, inspect the thread before intervening. Leave healthy work running.

For a direct handoff, create a `message` with a stable ID and evidence references. Send it once through the authorized host. Record `delivery` with the observed status, then have the recipient record `ack` after reading it. The Orchestrator handles delivery for system-generated user notices. When coordinating across hosts without shared workspace access, the Orchestrator records the verified recipient's acknowledgment on their behalf. Check approval scope and grant revision again before acting. Reconfirm approval after a change of owner, scope or revision.

Record the goal, acceptance checks and one delivery owner. Decompose only independent work. Give each agent the scope, constraints, relevant decisions, dependencies, acceptance checks and evidence links. Check the current assignment revision and capacity before staffing. Name the receiving agent in a direct request. Ask for only the needed decision or evidence. Track delivery separately from acknowledgment. Until acknowledgment, the sender retains responsibility. Avoid broadcasts and duplicate sends.

For example, an Engineering Lead owns a checkout fix. A Payments Engineer fixes duplicate charges and sends a patch and failing/passing reproduction to a QA Engineer. QA independently checks retries and ordinary purchases against the same revision. The lead resolves local failures and the Orchestrator resolves cross-team conflicts. After reassignment, reject evidence from the old revision and request a fresh check. A lead's approval does not replace independent verification.

The bounded Codex runtime also supports directed questions. Engineer and QA
turns and the Orchestrator's feedback turn receive registered roles and current
work. The recipient may return
`{"peer":"engineer","question":"Which guard handles a stopped child?"}`
to ask another registered peer. Heartbeats cannot initiate questions. For
example, QA asks the Engineer for clarification, the Engineer returns
`{"answer":"..."}`, and QA reviews the answer before deciding. Each handoff
allows up to two exchanges. Responders answer directly without nested questions. A QA question to any peer, including the Orchestrator, requires a fresh Engineer submission and independent QA review in the next round, even when the answer appears sufficient. The round limit bounds this recovery. Inspect pending action keys in .amp/swarm-runtime.json before resuming and use peer_exchanges in the completed result to trace exchanges. Immediately before host dispatch, the runtime rechecks the task revision, assignment and status. Local validation and host dispatch cannot be atomic, so a change can still race with a send. Stop and reconcile already-sent work against the current assignment before continuing. The runtime pins the initial grant revision. Replacing the grant blocks new host dispatch even if the replacement still authorizes the action.
The runtime routes messages and generates journal acknowledgments. It stops on
invalid replies or uncertain delivery and requires reconciliation before
resuming. See the runtime guide in `docs/swarm-runtime.md` for a discovery
example. Host delegation and permissions remain separate.

For cross-host work, send only authorized assignment details, evidence and the requested decision. Use stable host and thread IDs. On a direct user correction, act within permissions immediately, update the assignment and notify the lead and Orchestrator of changed dependencies. Record corrections with `direction` as user and route the generated inbox notices to affected agents. Use `stop` for a halt. Only the user can lift a user stop. Exploratory conversation leaves the assignment unchanged. The Orchestrator reconciles accepted changes in the workspace.

## Separate scheduled management run

For an approved Swarm, use the runtime's background by default with 300-second supervision. Use `--foreground` for an explicit foreground preference. The existing scoped launch or resume approval covers routine supervision. Preserve pauses, stops, expiry and host approvals. Configure separate scheduled management only after explicit authorization and the capability checks above. Use the following template for the standalone Orchestrator run, substituting the project, grant reference, model, cadence and limits. It requires workspace access and is separate from the Watch heartbeat.

```text
AMP Swarm management | project {{PROJECT}} | grant {{GRANT}}
Run as the authorized Codex Orchestrator on {{MODEL}} with AMP.
Read current project journal, user instructions and grant. Verify identity,
revocation, capacity, budget and pending delivery before each action.
Use begin with a unique run ID and if_sequence. Stop if rejected.
Pass run on every Orchestrator write. Recheck the 900-second lease
before acting. Never continue on an expired lease or reuse its ID.
Reconcile assignments and direct user changes. Leave healthy agents running.
Resolve blocked dependencies, approve only delegable scoped actions and
verify current-revision evidence independently. Reconcile uncertain sends
before retrying. Hold affected actions on outages or uncertain authority.
Use end with the same run ID. Report only verified milestones, material risks,
decisions needing the user or completion. Stay quiet when unchanged.
```

Schedule active work every 5 minutes and less often when idle if supported. Wake on reported blockers only when the host supports authorized immediate triggers. Otherwise disclose that recovery waits for the next scheduled run. Serialize overlapping runs, recheck ownership and capacity after restart, and never treat an expired reservation as permission to duplicate work. If the host cannot enforce the required coordination, hold conflicting operations.

## Recovery and delivery

Anchor progress to the latest inbound request or correction and its revision. Compare subsequent results with the unmet checks. Leave healthy workers running through credible checkpoints. For an idle thread, inspect the last verified result and pending delivery before requesting the smallest authorized next action. Bound retries by underlying cause across handoffs, and pivot only on a distinct prediction. Hold uncertain delivery for reconciliation. Stop on revocation, pause or expiry.

Before declaring completion, verify that the direct asker and manager or Orchestrator received the current result with verified acknowledgment. Send missing reports under the existing grant and reconcile acknowledgment separately. A sent message or worker completion claim alone cannot close the handoff. Keep responsibility until acknowledgment.

During coordination outages continue authorized independent work, queue notifications and hold potentially conflicting changes. Reconcile pending sends and acknowledgments after reconnecting. Retry only after confirmed non-delivery and a current grant check. Honor stops immediately. Preserve bounded recovery attempts across handoffs. Reopen exhausted routes only on changed evidence or authority.

Verify each acceptance check against the current artifact and revision. An unchanged heartbeat stays quiet. Report verified completion once, release capacity and keep evidence references. Distinguish local fixture results from live host behavior. For a matched comparison, prepare unseen task pairs with the same acceptance checks and comparable difficulty. Give solo Luna Medium with AMP and Swarm Luna Medium with AMP equal time, model and spending limits. Keep answer keys hidden from agents. Record each run's verified outcomes, elapsed time, measured spend where available, duplicate work and user interventions. Score both against the same independent checks. Report missing measurements and per-task differences. Repeat with fresh pairs before drawing a general conclusion. Do not claim live gains from fixtures.

## Watch compatibility

[AMP Watch](watch.md) remains available with its saved roster, grant and schedule. Its checks use only authorized thread reads and sends. Never load this playbook, access files or invoke the CLI during a saved Watch heartbeat. Perform setup and project journal reconciliation in separate authorized management runs. Do not migrate existing monitors automatically.

## Coordination decisions

Consult when authorized and a consequential recovery choice survives a local replay. Skip advice when a receipt, grant or assignment revision resolves it. Use sanitized evidence in a separate interactive session.

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Which offline test distinguishes a delayed acknowledgement from an unrecorded delivery after a restart?",
  "evidence": [
    "The journal records one intent and an uncertain send. The receiver was offline at the last check.",
    "The host offers delivery history but lacks idempotent sends. The receiver can reconcile message IDs."
  ],
  "constraints": ["Keep the send on hold. Use local fixtures and preserve the original intent."],
  "payload": {}
}
```

## Journal compatibility

Swarm requires version 2 journals. Version 1 and unknown versions are rejected with `unsupported_journal_version`. Preserve historical files and use a fresh journal directory. If prior work must be carried forward, review the original evidence independently and record current assignments and approvals in the new journal. Never edit the historical hash chain.
