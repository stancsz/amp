---
name: baby-astra
description: Prepare one bounded Baby Astra text consultation when a specific decision, correction, insight or brief is missing.
---

# Ask for the smallest useful contribution

Name the next action and what could change it. If one local check settles it, run that check and stop. If a required fact is missing, ask for that fact instead of guessing.

Choose one shape. Use `decide` for distinct labeled options, `improve` for a draft needing one correction, `ask` for one unresolved question, or `prompt` for a complete brief. Keep the decisive observation and non-negotiable constraint. Drop history, secrets and unrelated files. Never silently truncate a condition to fit a budget.

Give the caller the proposed packet and one acceptance check. When reviewing an independently supplied answer, verify the option belongs to the request or test the correction locally. Treat insufficient evidence, abstention, partial output and uncertain dispatch as stops. Do not chain skills or retry automatically.

## Offline example

Validate one sanitized packet via `babyastra validate --request -` on stdin if available. Use --provider codex only with an enabled build and explicit authorization for all supplied data. Never use fake output as advice or retry automatically.

```json
{
  "schema_version": 1,
  "operation": "decide",
  "goal": "Choose a compatible migration.",
  "constraints": [
    "Old readers reject extra keys."
  ],
  "payload": {
    "options": [
      {
        "id": "A",
        "text": "Extend v1 in place"
      },
      {
        "id": "B",
        "text": "Offer a separate v2"
      }
    ],
    "why": true
  }
}
```
