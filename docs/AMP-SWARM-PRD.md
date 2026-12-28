# AMP Swarm visible work and status

## Goal

A person opening a role chat or project overview can see what is happening,
who owns the next step and where help is needed. The user-facing default is
one short plain-language brief and 2–4 concise bullets.

## Current state and scope

The Rust journal records agents, teams, tasks, messages, receipts and leases.
The CLI exposes status, org, tasks, inbox and history. The skill directs host
messaging and review. The journal cannot inspect a chat or prove a host send.

This PRD proposes the user-facing view. It does not implement an expandable
interface or automatic refresh. Where the host cannot render expandable
details, provide a short reference and a way to request authorized details.

## User-facing status

Show one short brief and 2–4 bullets about current work, next steps, blockers
or status. Combine related points and omit empty categories. Include owner,
task and last meaningful update where needed. Do not invent work to fill space.

- Each persistent role chat shows its own work and relevant handoffs.
- The project overview shows the Orchestrator's work, active children,
  outstanding deliveries and blockers without opening every chat.
- Distinguish assigned, working, awaiting review, blocked, verified and unknown
  when evidence supports the distinction. A live lease does not prove task
  progress. Label stale information with the last observed update.
- Distinguish message intent, observed send, recipient acknowledgment and
  verified work. A journal entry alone does not prove host delivery.
- Refresh on assignment, blocker change, review, acknowledgment and completion.
  Avoid repeating unchanged acknowledgments or periodic status noise.

This format applies only to the user-facing view. Agents may use their own
communication formats. Preserve A2A and tool protocol payloads as required.

## Orchestrator reporting

Each Orchestrator posts a project brief in its own host thread. Use one short
brief and 2-4 concise role-attributed bullets with accessible thread or evidence
links. Report material changes, blockers and next steps with owners. Include the
Orchestrator's own work and surface nested teams through their actual leads.
Label relayed updates with their source. A relay is distinct from a native post
by the role. Mark inaccessible links or unknown status explicitly.

Example

The retry fix is ready for review. The nested investigation needs a fixture.

- [Engineer](codex://threads/ENGINEER_THREAD_ID) - Submitted the fix.
- [QA](codex://threads/QA_THREAD_ID) - Reviews the current revision next.
- [Engineering Lead](codex://threads/LEAD_THREAD_ID) (relay from [Analyst](codex://threads/ANALYST_THREAD_ID)) - Requests the
  missing fixture from its owner.

Check the summary against task revisions, available host readback and receipts.
Check links, attribution and next ownership. Keep acknowledgment distinct from
verified work. Suppress unchanged heartbeat noise. Keep raw JSON, logs and
private reasoning out of the user brief. Preserve A2A and tool formats unchanged.

## Teams and drill-down

Each lead or manager view shows its actual direct child roster. Show each
child's role, current task, status, last update and a link to the role chat
when available. Expanding a child shows its short brief, bullets and next
work. A child that leads a team exposes its own roster in the same way.
The overview surfaces active children and their parent relationships.

Use the journal for declared persistent team membership and host readback
for available live status and chat links. Distinguish these sources. Flag
missing, duplicate or conflicting parent links instead of silently inventing
a roster. The host may expose temporary child events without a complete
current tree.

Distinguish persistent role chats from temporary host subagents. Show temporary
children when the host exposes them, with available status and links. Do not
require a sidebar chat for each temporary worker. If the host cannot list a
team or read a child, mark it unavailable or unknown. Preserve completed
children in the expandable history and label stale children with their last
observed update. Do not infer that a missing child finished.

For deterministic task staleness, use the journal's task update time and the
current 1,800-second progress threshold. Keep agent lease time separate.
A task updated at time 100 is stale at 1,900 even if its agent ticks at 1,800.
For host-only children, show the observed host timestamp and mark freshness
unknown when the host supplies no reliable update time. Recheck timestamps
when refreshing the view.

## Example

Before, the primary chat receives a proposal object, request hashes, a long
command and a verbose acknowledgment with no useful next step. Those machine
values belong in the evidence view.

After

The Engineer is fixing scoped recall. QA is waiting for the new revision.

- Current work — Engineer is testing the WAL read.
- Next — QA checks the committed revision.
- Blocker — No blocker reported.

The Engineering Lead can expand the Engineer and QA roster. The Engineer's
own child team appears under that role when the host exposes it.

## Details and evidence

Keep structured payloads, exact identifiers, commands, hashes, timestamps and
logs available separately for authorized inspection. Link each summary to
the relevant task revision and receipt or evidence record. Preserve original
machine payloads for tools. Details can show sender, recipient, delivery and
acknowledgment state, verifier and artifact reference.

Do not expose private reasoning, secrets, private note contents or unnecessary
personal data in summaries or details. Show concise work outcomes and next
steps. If evidence is unavailable or access is denied, say so and keep the state
unknown. Do not fabricate a receipt.

## Acceptance

- Opening a role chat or overview shows one brief and 2–4 useful bullets with
  no raw JSON, hash strings, command dumps or verbose logs by default.
- A manager with a child team and a task of its own shows both. Its direct
  roster is discoverable and nested teams expand to individual briefs, status
  and next work. The overview surfaces active children without opening chats.
- Child results and acknowledgments update the correct parent and role views.
  Test completed, stale, duplicate, missing and conflicting children, and a
  temporary host child without a persistent chat link.
- A stale task with a healthy lease remains visibly stale. Missing host
  evidence is labeled unknown and does not appear delivered or verified.
- Requesting details reveals exact authorized identifiers and evidence without
  changing machine payloads. Restricted details stay restricted. A2A messages
  retain their required formats.
- Test both a sparse state and a busy nested team with long machine payloads.
  Both remain readable in the default view. Unchanged heartbeats do not add
  repetitive chat messages.
- Exercise the supported host view and fallback separately. Record unavailable
  host capabilities as unverified.
