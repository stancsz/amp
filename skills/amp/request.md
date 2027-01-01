## Consultation examples

For advisor review and dispatch, supply trusted task and turn IDs and set AMP_SOURCE_REVISION from the current inputs at each boundary. Keep the original review digest. Set AMP_AUTHORIZED_PROVIDER only for the approved provider on the authorized dispatch. Never infer spending permission from credentials.

Pick one question at the point where the answer would change the work. These are alternatives within the same allowance.

- **Intent** — “Given [confirmed goal and constraints], which obligation could this approach miss? What observation would expose it?”
- **Creative direction** — “What different approach would better serve [audience] within [constraints]? How could we compare the results?”
- **Final delivery** — “What would disappoint the user despite [passing checks]? Identify the most valuable remaining action or explain why stopping is justified.”
- **Before editing** — “Both [A] and [B] pass [check]. Given [caller behavior], what could silently change? Pick the safer approach and show one input with observable results for both.”
- **Before committing to a method** — “Given [constraints and tie breaks], should I use [A] or [B] for [outcome]? Show the smallest case where the choice matters and the expected result.”
- **When checks could give false confidence** — “Given [allowed changes], [actual results] and [unverified claim], what wrong result could still pass? Which observation would expose it?” Run known checks first. Never ask for approval of a known failure.
- **When stuck between causes** — “Should I change [X] or [Y] after [observations]? Give the cheapest experiment that separates [cause A] from [cause B] and predict each result.”

## Request shape (v1)

Every packet has `schema_version: 1`, `operation`, `goal`, and `payload`. Put observations in the optional top-level `evidence` array and requirements in the optional top-level `constraints` array. Both arrays contain strings. Use only the operation's declared payload fields:

- `ask`: `{}`. Put the actual question in `goal`; never add `question` or `context` keys to the payload.
- `decide`: `{"options":[{"id":"A","text":"First option"},{"id":"B","text":"Second option"}],"why":true}` (`why` is optional).
- `improve`: `{"draft":"Text to correct"}`.
- `prompt`: `{"task":"Task to brief"}`.

The CLI rejects unknown fields, including unsupported payload keys, as `invalid_json`. Validate the corrected packet locally before any dispatch.

## Offline example

Validate examples locally. Synthetic responses test plumbing only.

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Objective: Keep old readers working while adding a field.\nProposed approach: Extend v1 with an optional field.\nUnresolved question: Should we extend v1 in place or offer a separate v2? Give the reason, a counterexample and a test.",
  "evidence": ["Luna proposes extending v1. Existing readers reject unknown fields."],
  "constraints": [
    "Existing readers must keep working."
  ],
  "payload": {}
}
```

See [Recovery lessons](references/lessons.md) for verified project observations.
