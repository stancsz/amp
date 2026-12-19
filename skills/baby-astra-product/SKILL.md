---
name: baby-astra-product
description: Review a disputed product decision when a user outcome, release scope or compatibility trade-off could change the recommendation.
---

# Test one product assumption

Draft a recommendation before asking for review. Identify the affected user, their current workflow, the proposed change and the cost of getting it wrong. If usage evidence or a documented promise decides the issue, cite it and stop.

Keep the disputed default, opt-in behavior and rollback path in the packet. Preserve the strongest rejected alternative when omitting it would change the decision. Ask for the most consequential correction or PASS. Skip full rewrites and requests for general approval.

Return the original decision, any justified change and one observable acceptance test. Replay the existing user journey and the new one. Reject a correction that silently broadens scope. Treat PASS as a review opinion, never as evidence that either journey works.

## Offline example

Validate one sanitized packet via `babyastra validate --request -` on stdin if available. Use --provider codex only with an enabled build and explicit authorization for all supplied data. Never use fake output as advice or retry automatically.

```json
{
  "schema_version": 1,
  "operation": "improve",
  "goal": "Find one reason to change this rollout, or pass.",
  "evidence": [
    "Existing scripts parse one plain label."
  ],
  "constraints": [
    "No client migration this month."
  ],
  "payload": {
    "draft": "Enable JSON output by default and offer --text for existing clients."
  }
}
```
