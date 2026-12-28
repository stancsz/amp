# Cross-project Swarm collaboration

## Goal and scope

A downstream project lead can report a reproducible AMP problem to the AMP lead,
receive an independently verified fix or decision, and verify it in the
downstream workflow while continuing unrelated work. Start with two named
leads and one issue lifecycle.

This is a proposed collaboration workflow. The [Swarm guide](../skills/amp/references/swarm.md)
already supports direct host messaging, local journals, grants, task revisions,
receipts and leases. Its journal cannot send messages, inspect host chat or
prove another project's work. The proposal adds a consistent cross-project
handoff convention using those capabilities. It does not require a new
scheduler, shared write authority or automatic dispatch.

## Evidence and limits

The [Swarm baseline](research/2026-12-28-swarm-baseline/README.md) describes
the modeled coordination checks. Improver and Dogfooder
coordinated AMP and agent-professions work through addressed host messages,
with separate project ownership. Their thread history demonstrates the
coordination pattern. It does not establish reliable delivery for every send
or a measured productivity gain.

## Proposed workflow

1. Each lead checks the other lead's host identity, current ownership and
   applicable communication permissions. Check both project grants and any
   separate host restrictions. An explicit Swarm request permits launch or
   resume within its current grant. Ask only before expanding authority or
   when the host requires confirmation.
2. Send a sanitized issue directly through the authorized host. Include a
   stable correlation ID, affected revision, reproduction, evidence reference,
   impact and requested action. Record local intent and the observed receipt
   separately. Read back the exact ID and body in the recipient thread.
   A returned turn ID alone does not establish delivery.
3. The receiving lead acknowledges, requests information or declines with a
   reason. Each lead owns staffing, assignments, budgets and writes in its own
   project. Continue independent eligible work while the issue is pending.
   Record a local receipt reference without registering an external lead as
   a local agent.
4. Return a decision or fix with the tested revision, commands, results and
   limitations. Distinguish a tested checkout from an installed release.
   The requester checks the relevant version and reruns the affected
   acceptance check before closing the issue.
5. For an uncertain send, inspect the recipient thread for the exact message.
   Do not resend an ambiguous message. A sent message without a reply remains
   pending acknowledgment. An authorized proxy may record the actual reply
   as the proxy actor, citing its source. Never impersonate the recipient.
   Escalate an unresolved issue once to the appropriate lead with the missing
   capability and next check. Suppress repeated escalation until evidence,
   ownership or the next action changes. Reconcile pending receipts and
   active ownership before resuming.

## Boundaries and failure handling

Keep grants, budgets, worktrees and single-writer ownership separate.
Communication grants no permission to edit, publish, launch or expand scope
in the other project. Respect stops, expired or revoked grants, budgets and
host permissions. A lease is not proof that a host turn is active or stopped.
Verify ownership before reassignment. Resolve actual paths and check overlap
before parallel edits. Share only authorized, sanitized evidence.

If a lead cannot read or message the other thread, record the capability gap
and keep the issue pending. Continue independent work within the grant.
Use existing local message, acknowledgment and revision records where
applicable. Cross-project references are evidence links, not proof of host
delivery or a shared journal transaction.

## Acceptance checks

- With two authorized projects, a downstream lead reports a reproducible issue.
  The AMP lead acknowledges the exact issue and makes an ownership decision.
  A manager performs a task and routes an independently reviewed result through
  a QA-to-developer-to-QA repair loop.
- A downstream task blocked on the issue leaves unrelated ready work runnable.
  The returned result identifies the tested revision and installation status.
  The requester reruns its affected check before closing the issue.
- Simulate a lost acknowledgment, duplicate or ambiguous send, stale revision,
  unavailable host and restart. Verify no false completion, duplicate work or
  unauthorized action. Test an authorized proxy receipt and a mismatched
  message body. Check conflicting grants and absent evidence hold the affected
  action while independent work continues.
- Compare a bounded, authorized live pilot with a comparable manual handoff.
  Measure acknowledgment time, verified resolution time, dispatches, duplicate
  work and human interventions. Report modeled and live results separately.
  Record host limitations and exact revisions. No productivity claim follows
  from simulation alone.

## Tradeoff

Start with named leads and existing host controls. Broader discovery or
automatic routing would add identity and permission complexity. Consider it
only if measured handoffs improve without increasing false completion or
duplicate work.
