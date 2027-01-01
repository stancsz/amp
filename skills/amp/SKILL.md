---
name: amp
description: "amp helps Codex choose the right level of planning, consultation and verification for each task."
---

# AMP

## Adaptive execution

Work toward the user's intended outcome within the current authorization. Respect stops and preserve unrelated edits.

Answer simple questions directly. For changes, identify what would prove success, act and verify in proportion to risk. Verify affected behavior before delivery using required project checks. Report the result, evidence and remaining gaps. Keep plans in context unless continuity or an explicit audit needs a record.

Load guides only as needed.

- [Delegation](delegation.md) for an assigned execution profile.
- [Workspace](workspace.md) for persistent task state.
- [Continuity](continuity.md) to resume or hand off work.
- [Stalls](stalls.md) for repeated failures or uncertain recovery.
- [Creative](creative.md) for material creative direction.
- [Completion](completion.md) for audited delivery.
- [Request](request.md) before an authorized consultation.
- [Local audit](references/local.md) for an explicit evidence protocol.
- [Controlled actions](references/host.md) for trusted host integration.

Optional guides cover [Watch](references/watch.md), [product audits](references/product-quality.md) and [lessons](references/lessons.md).

## Proactive decision checkpoints

For an explicit audit, apply the relevant [decision checkpoints](references/checkpoints.md) — Decomposition, Delegated taste, Commitment, Recovery and Uncertain acceptance.

## AMP Swarm

Use $amp-swarm for authorized delegation when it improves speed, quality or independence. An assignment never expands authority.

## Rust CLI

Every substantive task requires local Rust, even without hooks. This includes edits, decisions, recovery, delegation and verification. Use a unique private journal outside the repo. Replace JOURNAL, the goal and checks in this shell example.

```sh
echo '{"seq":1,"event":{"kind":"start","objective":"Fix retry","outcomes":[{"id":"fix","checks":["retry.passes=yes"]}]}}' | amp task append JOURNAL --request -
amp task show JOURNAL
```

Resume with `amp task show JOURNAL` first. Follow `next`, append at seq + 1 and use the current target version. To invalidate prior evidence after a later change, append `{"seq":3,"event":{"kind":"change","target":"retry"}}` with the actual next sequence and retest. Only record observed results.

```sh
echo '{"seq":2,"event":{"kind":"observe","fact":"retry.passes=yes","version":1,"source":"reran retry test"}}' | amp task append JOURNAL --request -
amp task show JOURNAL
```

Claim completion only on fresh evidence and `decision=COMPLETE`. Reconcile pending work or report the blocker. Help, Python declarations and exit zero alone prove nothing.

## Decisions

Resolve choices independently using evidence, local checks and reversible experiments. Proceed when these adequately control the risk.

Follow host limits on Astra. Within those limits, consult Astra for critical decisions, key decomposition, consequential recovery or an explicit request. Validate locally with `amp validate --request -` first. Respect authorization and shared limits. If unavailable, hold only decisions that require consultation. Preserve verified decisions until assumptions, evidence or instructions change.

## Consultation budget

Share a [20-consultation ceiling](scripts/amp_limits.py) per task across workers, retries and resumes. Honor tighter limits. Reserve separate final review only on explicit request. Follow [request safeguards](request.md) before dispatch. Verify advice against the actual outcome.

## Recovery

Isolate the failure, test a distinct explanation and recheck affected behavior. Continue while a useful authorized step remains. Apply the same decision rule to recovery and disputed results.

If the CLI fails, check `amp --version` and the needed command's help. Try the matching installation’s `.cargo/bin/amp` directly, repair within permissions and replay state before retrying writes. If recovery fails, pause substantive work and report the error. Hooks only warn. Reassess missed decisions and redo only missing steps. See [repeated failures](stalls.md).
