---
name: baby-astra-engineering
description: Challenge a proposed code fix with one invariant, counterexample or regression test when local evidence leaves a correctness question.
---

# Find a test that can disprove the fix

State the invariant and the smallest failing input. Run a focused reproducer first. If a local syntax check, type check or failing assertion identifies the repair, fix it within scope and rerun before requesting anything.

For an unresolved case, include the relevant branch or contract, observed failure and proposed repair. Ask for one counterexample that separates a correct implementation from a plausible shortcut. For a small authorized code excerpt use --attach with a sanitized UTF-8 source file. Avoid sending the whole repository.

Check the baseline fails for the intended reason, the repair passes and a deliberately invalid variant fails. Use isolated fixtures for negative controls. Verify the test actually ran. If the test or guard changed, rerun all three under the same final guard. Report remaining uncertainty when any control is unavailable.

## Offline example

Validate one sanitized packet via `babyastra validate --request -` on stdin if available. Use --provider codex only with an enabled build and explicit authorization for all supplied data. Never use fake output as advice or retry automatically.

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Which single negative control would catch a false pass?",
  "evidence": [
    "The runner exits zero when a test filter selects no tests.",
    "The patch only checks process exit status."
  ],
  "constraints": [
    "Use a disposable fixture."
  ],
  "payload": {}
}
```
