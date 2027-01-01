---
name: amp-swarm
description: "Coordinate authorized teams, ownership, handoffs and recovery."
---

# AMP Swarm

Work solo by default. Delegate only when authorized and useful. Follow [AMP](../amp/SKILL.md) for decisions, recovery and shared limits.

## Coordination

Reuse qualified workers. Use only the workers needed. Count the lead and nested workers toward applicable limits. For setup alone, leave workers idle.

Give each task one owner, a clear outcome and relevant constraints. Keep independent QA separate from implementation. Continue independent work while workers execute.

Include “Use $amp and its Rust CLI for every task” in every worker prompt. Give workers separate journals. Route material decisions through the lead using [AMP checkpoints](../amp/references/checkpoints.md) before dependent work. The lead owns one shared 20-call ceiling across workers, retries and resumes.

## Rust CLI

With or without hooks, start the parent with `amp task append JOURNAL --request -` as in [AMP](../amp/SKILL.md) or resume with `amp task show JOURNAL`. On CLI failure try the matching `.cargo/bin/amp`, repair within permissions and reread state. Pause substantive work if recovery fails.

1. For an existing project read `amp swarm tasks PROJECT_DIR` and `amp swarm status PROJECT_DIR`. Use the [journal examples](journal.md) with JSON on stdin. Link each `amp swarm task PROJECT_DIR -` to the parent outcome by ID, scope and checks.
2. Record intent before delegation. Only the host can launch an authorized worker. Bind its real thread with `amp swarm agent`, then `amp swarm assign` one owner and revision. Record `amp swarm message` before sending, then observed delivery and acknowledgment. Reconcile uncertain sends before retrying.
3. Check `amp swarm submit` evidence independently. Record `amp swarm verify` and reread `amp swarm tasks PROJECT_DIR`. Require verified status for the assigned revision before recording the parent observation and checking `amp task show JOURNAL` for COMPLETE.

See [Watch](watch.md) for scheduled monitoring.

## Execution

Respect permissions, dependencies, pauses and budgets. Leave healthy workers alone. Reconcile assignments and uncertain sends before retrying.

## Delivery

Return results, evidence and unresolved risks. The lead integrates and verifies the current revision. Use the [journal](journal.md) for persistent coordination and [Watch](watch.md) for scheduled monitoring.
