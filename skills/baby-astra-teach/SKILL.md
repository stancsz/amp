---
name: baby-astra-teach
description: Design a short hint or worked demonstration and an unseen transfer test when the goal is learning a reusable capability.
---

# Check what transfers

Identify the missing concept from an actual attempt. If the learner already succeeds independently, stop. For a one-off blocked task, focus on the next check instead of starting a lesson.

Choose either one hint targeting the misconception or a small worked example when the learner needs the method demonstrated. Use a different example from the assessment. Ask for a brief that explains the decisive observation and when the method does not apply. Keep the unseen test and answer key private.

Have the learner solve a fresh case without help, then try a similar-looking case where the rule would be wrong. Record independent success, misuse and remaining gaps separately. A copied solution proves no transfer. Do not save, activate or claim a learned skill from a single example.

## Offline example

Validate one sanitized packet via `babyastra validate --request -` on stdin if available. Use --provider codex only with an enabled build and explicit authorization for all supplied data. Never use fake output as advice or retry automatically.

```json
{
  "schema_version": 1,
  "operation": "prompt",
  "goal": "Teach the difference between a passing test and an empty test selection.",
  "payload": {
    "task": "Write one short demonstration with a toy test runner. Show how to verify the executed test count."
  }
}
```
