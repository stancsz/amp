# Next feature · Cross-project Swarm collaboration

## Recommendation

See the [observer findings](research/2026-12-28-swarm-observer/README.md)
for the working-manager model, a reproduced commit-boundary defect and an
isolated registry simplification experiment.

Make direct collaboration between independently owned Swarms a first-class
workflow. The user requested this as the next AMP Swarm feature on 2026-12-28.
The goal is to let a team using AMP report a product problem to the AMP team,
receive a verified fix or decision, and continue its own work throughout.

The entry point should remain a simple `$amp swarm` request. The host should
reuse healthy qualified roles or create the minimum team needed for the goal.
The manager owns an actionable task, routes work to the right peer, and closes
only after independent verification and acknowledged result delivery. Keep
project grants separate when the work crosses repositories.

## Evidence

The AMP improver (`codex://threads/01a2bb59-31c6-7d30-a400-aec2e40e65cb`)
and AMP dogfooder (`codex://threads/01a2bbe1-b71a-7ef1-9653-a1e32406c8e4`)
demonstrated the collaboration pattern in their conversation:

- Improver owned AMP core and skill fixes. Dogfooder owned agent-professions
  delivery and its QA.
- Improver contacted Dogfooder directly to align scope and request observed
  failures, commands and receipts. Dogfooder acknowledged ownership and
  continued independent work in an isolated worktree.
- Improver shared baseline results, distinguished installed runtime from the
  checkout, and communicated release progress. The user subsequently authorized
  publishing first.

These observations come from thread messages. They establish a useful
coordination pattern. Reliable host delivery, acknowledgment and measured
productivity gains still need verification.

## Proposed workflow

1. Discover the other project's authorized lead and verify its host identity,
   scope and current ownership. Record a cross-project relationship explicitly.
2. Send a structured issue with a correlation ID, reproduction, evidence
   reference, affected version, impact and requested action. Record delivery and
   acknowledgment separately. Keep the sender responsible until acknowledged.
3. The receiving lead accepts, requests information or declines with a reason.
   It assigns work within its own project and grant. Each side continues
   independent eligible work while the issue is pending.
4. The receiving lead returns a fix or decision with revision, verification
   commands, results and limitations. Distinguish a tested checkout from an
   installed release. The requester checks the relevant version and reruns its
   affected acceptance check before closing the issue.
5. Escalate unresolved ownership or priority conflicts to the respective
   leads and, when necessary, the Orchestrator. Record unresolved handoffs on
   stop or resume and reconcile uncertain delivery before retrying.

## Scope and safeguards

Reuse Swarm's message, acknowledgment, revision and lease concepts where
possible. Keep project grants, budgets and worktree ownership separate.
Cross-project communication grants no write, launch, resume or publication
authority. Share only authorized, sanitized evidence. Deduplicate retries by
correlation ID and preserve a receipt trail. Require the existing scoped
approval for every Swarm launch or resume.

## Acceptance checks

- From one authorized `$amp swarm` request, the host creates or reuses the
  needed roles, records actual thread identities and confirms task receipt.
  Exercise manager-owned work and a QA-to-developer-to-QA repair loop on the
  same revision. Preserve healthy workers and surface unavailable hosts.
- Measure total dispatches, manual routing and source lines against the
  current workflow. Prefer the existing Rust journal and host controls over
  another runtime, and retain the checks that catch false completion.
- A downstream lead reports a reproducible issue to the AMP lead and receives
  an acknowledgment and an ownership decision.
- A blocked downstream task leaves independent work runnable. A verified fix
  identifies its revision and installation status, and the downstream lead
  verifies the affected workflow before closing the issue.
- Lost acknowledgments, duplicate sends, stale revisions, unavailable hosts
  and restarts do not cause duplicate work or false completion.
- Conflicting grants, unavailable evidence and unapproved cross-project
  actions produce an explicit hold or escalation.
- A deterministic simulation covers both projects and failure paths. An
  authorized live pilot measures acknowledgment time, time to verified
  resolution, duplicate dispatches and human interventions against a
  comparable manual handoff. Report simulated and live results separately.

## Tradeoff

Cross-project coordination adds identity, permission and receipt handling.
Start with two named leads and one issue lifecycle. Expand to broader
discovery or automatic routing only if the pilot shows fewer manual handoffs
without increased duplicate work or false completion.
