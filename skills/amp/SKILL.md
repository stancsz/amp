---
name: amp
description: "amp: baby astra — Use $amp for integrated product and engineering review, recovery, visual, video and audio analysis, teaching or a focused consultation."
---

# amp: baby astra

## One invocation, one answer

On every invocation read all linked guides below, including video. Evaluate every check against the same goal and evidence. Combine applicable findings in one response. Never ask the user to choose a specialty. A guide's stop condition ends that check only, except for user stops, permission boundaries and the blocking recovery gate. Treat each sample as an example, never as a separate dispatch.

1. [Recovery](references/recovery.md) — Check completion, permission, prior failures and the next verifiable action first.
2. [Product](references/product.md) — Identify affected users and commitments.
3. [Engineering](references/engineering.md) — Test the invariant and a counterexample.
4. [Visual](references/visual.md) and [video](references/video.md) — Check supplied regions, frames and time windows.
5. [Audio](references/audio.md) — Align audible events with the same source clock.
6. [Teaching](references/teach.md) — When learning matters, plan a fresh transfer check.

For example, for a late tutorial cue, compare frame and sound timestamps against the expected behavior, then test the fix on a second cue. Without media, report the missing evidence if it matters. Do not capture, transmit or fabricate observations. Skip irrelevant actions and avoid a checklist in the answer.

State the next action and acceptance check. Resolve locally when possible. Otherwise merge unresolved evidence into at most one authorized request below. Verify the result independently against the original goal.

## Blocking recovery gate

On entry, read the latest failure evidence, including an inherited handoff. An evidence-free timeout or two same-cause failures on a runnable task blocks broad execution. The next execution MUST be a smaller, discriminating check of the failed prerequisite. For an identity timeout, run identity-only verification on the intended target first. Source edits do not discharge this gate. Broad execution is forbidden until that direct check passes; if it fails, change the diagnostic path again. Verify targeted repairs before full acceptance.

For shell-executable broad QA after this gate is triggered, MUST use [recovery_gate.py](scripts/recovery_gate.py) from the installed skill directory. Supply a JSON object on stdin with separate `preflight` and `broad` argument arrays. The wrapper runs the preflight first and never starts broad execution if preflight fails, times out or cannot launch. Set a suitable per-command `--timeout`; verify the preflight output and the original acceptance artifact. Do not dispatch the broad command directly. The guard enforces ordering only for commands sent through it; for UI or other tools, enforce the same prerequisite explicitly before the broad action.

From the project directory, use this command shape (replace `<skill-dir>` with the actual installed skill path):

```sh
echo '{"preflight":["python","qa.py","identity"],"broad":["python","qa.py","full"]}' | python "<skill-dir>/scripts/recovery_gate.py" --timeout 60
```

Use the actual target's identity or other discriminating prerequisite. If identity already passed and a repair was made, use the targeted repair check as the guarded preflight. The JSON has exactly two keys; timeout is a CLI flag.

Name the next action and what could change it. If one local check settles it, run that check and stop. If a required fact is missing, ask for that fact instead of guessing.

Choose one shape. Use `decide` for distinct labeled options, `improve` for a draft needing one correction, `ask` for one unresolved question, or `prompt` for a complete brief. Keep the decisive observation and non-negotiable constraint. Drop history, secrets and unrelated files. Never silently truncate a condition to fit a budget.

Give the caller the proposed packet and one acceptance check. When reviewing an independently supplied answer, verify the option belongs to the request or test the correction locally. Treat insufficient evidence, abstention, partial output and uncertain dispatch as stops. Never dispatch per guide or retry automatically.

## Mandatory execution-path change

Before broad or costly work, identify the next smallest check and its observable pass condition. Run it first when it can rule out a costly failure. An inherited or new timeout invokes the blocking recovery gate above. Identify the failed assumption, switch to a narrower discriminating check and verify its result before another broad attempt. For broad QA, prove the environment, target identity and one real artifact first. After a repair, retest the known failure before broader acceptance.

Keep the recovery trace to one line: failed assumption, changed action, expected evidence, actual result. Batch independent checks and reuse verified evidence. If the next check is clear, execute it immediately. If unclear, use the shared consultation with the objective, owner, last progress, elapsed time, failed assumption, remaining gates and dependency state; request one action with a concrete pass condition. Apply it and resume the original task in the same turn. Continue healthy jobs, reconcile existing jobs and receipts, and distinguish external blockers from runnable stalls. Stop when the original acceptance gates pass.

When measuring a workflow, define comparable independently accepted work units first. Record elapsed time, stall-to-new-evidence time, evidence-free timeouts, rework and external blocked time. Use these observations to tune triggers; a fixed time limit or tool-call count alone cannot establish a stall or a speedup.

## Request shape (v1)

Every packet has `schema_version: 1`, `operation`, `goal`, and `payload`. Put observations in the optional top-level `evidence` array and requirements in the optional top-level `constraints` array. Both arrays contain strings. Use only the operation's declared payload fields:

- `ask`: `{}`. Put the actual question in `goal`; never add `question` or `context` keys to the payload.
- `decide`: `{"options":[{"id":"A","text":"First option"},{"id":"B","text":"Second option"}],"why":true}` (`why` is optional).
- `improve`: `{"draft":"Text to correct"}`.
- `prompt`: `{"task":"Task to brief"}`.

The CLI rejects unknown fields, including unsupported payload keys, as `invalid_json`. Validate the corrected packet locally before any dispatch.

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
