# Swarm team coordination

Work solo by default. Delegate when authorized and useful for speed, quality or independent review. Swarm tracks ownership, evidence and handoffs. Only the host can launch workers or send messages. An assignment never expands authority.

## Coordination

Reuse qualified workers and count everyone against the applicable limits. For setup alone, leave workers idle. Give each task one owner, keep independent QA separate and continue independent work. The lead manages the [shared consultation budget](SKILL.md#consultation-budget) and resolves [material decisions](SKILL.md#decisions) before dependent work.

Use this assignment prompt with the actual scope and checks.

> Use $amp and its Rust CLI for every task. Own [outcome and revision] within [scope, permissions and limits]. Use your own private journal at [path outside the repo]. Verify [checks]. Return changed paths, evidence and unresolved risks. Route decisions outside your authority to [lead].

## Rust CLI

Keep the [parent journal](SKILL.md#rust-cli). Use the [Swarm journal examples](journal.md) for team state.

1. Check `amp swarm tasks PROJECT_DIR` on resume. Record intent with `amp swarm task` using the parent outcome ID before launch. Bind the real host thread with `amp swarm agent` and assign one owner and revision with `amp swarm assign`.
2. Record `amp swarm message` before sending. Record observed delivery and acknowledgment. Reconcile any uncertain launch or send before retrying.
3. Use `amp swarm attention PROJECT_DIR` to find blockers, stale assignments, reviews and missing handoffs. Check current evidence and ownership before acting. An old timestamp alone cannot establish a stall.

The lead alone follows up with workers using the [recovery prompt](references/watch.md#recovery-prompt). Leave healthy, paused and pending work alone. [Watch](references/watch.md) is optional scheduled thread monitoring under separate approval. It can alert the lead. Swarm never starts it.

## Delivery

Independently check `amp swarm submit` evidence for the assigned revision. Record `amp swarm verify` and reread `amp swarm tasks PROJECT_DIR`. The lead integrates and verifies the result before recording the parent observation. Check `amp task show JOURNAL` for COMPLETE and report any remaining risks.
