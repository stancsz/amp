---
name: amp
description: "amp — Use $amp for integrated product and engineering review, recovery, visual, video and audio analysis, teaching or a focused consultation."
---

# amp

## One invocation, one answer

On every invocation read all linked guides below, including video. Evaluate every check against the same goal and evidence. Combine applicable findings in one response. Never ask the user to choose a specialty. A guide's stop condition ends that check only, except for user stops, permission boundaries and the blocking recovery gate. Treat each sample as an example, never as a separate dispatch.

1. [Recovery](references/recovery.md) — Check completion, permission, prior failures and the next verifiable action first.
2. [Product](references/product.md) — Identify affected users and commitments.
3. [Engineering](references/engineering.md) — Test the invariant and a counterexample.
4. [Visual](references/visual.md) and [video](references/video.md) — Check supplied regions, frames and time windows.
5. [Audio](references/audio.md) — Align audible events with the same source clock.
6. [Teaching](references/teach.md) — When learning matters, plan a fresh transfer check.

For example, for a late tutorial cue, compare frame and sound timestamps against the expected behavior, then test the fix on a second cue. Without media, report the missing evidence if it matters. Do not capture, transmit or fabricate observations. Skip irrelevant actions and avoid a checklist in the answer.

## Start and execute

List the requested outcomes and the observation that would prove each. Check inherited failures, permissions and stop requests. Before costly work or review, test the assumption most likely to invalidate the result. Use the smallest check that can disprove it. Resolve clear local issues immediately.

For file identity, use `amp verify artifact --request -` with independent expected_path and observed_path, plus expected_sha256 when verifying a version. For a running target obtain the observed path from the actual process. A launcher hash proves only launcher identity. For tests use `amp verify tests --request -` with runner (cargo or unittest), exit_code and complete output. Confirm the intended test ran even when the count is positive. Missing or unsupported evidence leaves the claim open.

## Consult and follow through

Use at most one authorized consultation for an unresolved decision. Keep decisive evidence and constraints, remove secrets and unrelated history. Never silently truncate conditions. Validate locally first. Treat abstention, partial output, insufficient evidence or uncertain dispatch as stops for that consultation. Never retry automatically.

For each actionable recommendation, perform the next authorized check and record one disposition in the working context. Mark it verified with the observed result, a justified exception with contrary evidence or a concrete boundary, or pending. A plan or status update leaves it pending. A justified exception can close a recommendation while delivery remains open. Continue independent authorized work and preserve pending outcomes in handoffs.

## Blocking recovery gate

An inherited or new evidence-free timeout or two same-cause failures on runnable work block another broad attempt. Identify the failed assumption and execute a smaller discriminating check first. After an identity timeout verify the intended target directly. After a repair retest the known failure. Source edits alone cannot discharge the gate.

For shell-executable broad QA after this trigger, use the native guard from the project directory. Supply trusted, authorized argument arrays. The preflight must exit nonzero when the prerequisite fails.

```sh
echo '{"preflight":["python","qa.py","identity"],"broad":["python","qa.py","full"]}' | amp guard --request - --timeout 60
```

The timeout applies to each command. The guard enforces order, not relevance. If the guard is unavailable, leave broad execution blocked. The [legacy wrapper](scripts/recovery_gate.py) requires the same CLI. For UI tools explicitly verify the prerequisite before proceeding. If preflight fails, change the diagnostic and reconcile any surviving jobs before retrying. Record failed assumption, changed action, expected evidence and actual result in one line.

## Deliver

Reconcile every outcome against its target, version and requested property. Reopen affected claims after changes. Check the final artifact independently of any review judgment. Resume actionable work on CONTINUE. Stop on verified completion, a user stop or an evidenced blocker with no authorized path left. Distinguish an accepted handoff from completed delivery.

## Request shape (v1)

Every packet has `schema_version: 1`, `operation`, `goal`, and `payload`. Put observations in the optional top-level `evidence` array and requirements in the optional top-level `constraints` array. Both arrays contain strings. Use only the operation's declared payload fields:

- `ask`: `{}`. Put the actual question in `goal`; never add `question` or `context` keys to the payload.
- `decide`: `{"options":[{"id":"A","text":"First option"},{"id":"B","text":"Second option"}],"why":true}` (`why` is optional).
- `improve`: `{"draft":"Text to correct"}`.
- `prompt`: `{"task":"Task to brief"}`.

The CLI rejects unknown fields, including unsupported payload keys, as `invalid_json`. Validate the corrected packet locally before any dispatch.

## Offline example

Validate one sanitized packet via `amp validate --request -` on stdin if available. Use --provider codex only with an enabled build and explicit authorization for all supplied data. Never use fake output as advice or retry automatically.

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
