---
name: amp
description: "amp — Before committing to a consequential change, retrying a failed approach or accepting disputed results, use $amp to decide whether to consult Astra. Consult once when local checks leave a material choice open. Skip known fixes and routine approval."
---

# amp

## Before the first consequential action

After reading the guides and checking the baseline, choose **LOCAL**, **CONSULT** or **UNAVAILABLE** before committing to the method. Repeat this decision when a failure changes the plan or passing checks leave a required outcome in doubt. Keep one line in the working context with the decision, decisive observation and next action. Reuse it on resume.

- **LOCAL** — Name the evidence that settles the choice or the specific check that will decide it. Run that check now. If it leaves materially different options open, reassess before editing. Confidence in a proposed fix is insufficient.
- **CONSULT** — If an unresolved choice changes what you would do and the allowance, evidence and authorization are available, validate and dispatch now, before acting on that choice. Follow the same path for an explicit authorized request for Astra advice. Reading this skill, drafting a question and validating a packet do not consult Astra.
- **UNAVAILABLE** — Identify a spent or uncertain allowance, missing permission, unsafe evidence or unavailable provider. Respect the boundary. Continue independent authorized work and retain the unresolved risk.

Honor stops and pauses first. Use the first-match rules below. If an instruction requires a final judgment, reserve the single consultation for that judgment. Never spend it at both stages.

## One invocation, one answer

On every invocation read all linked guides below, including video. Evaluate every check against the same goal and evidence. Combine applicable findings in one response. Never ask the user to choose a specialty. A guide's stop condition ends that check only, except for user stops, permission boundaries and the blocking recovery gate. Treat each sample as an example, never as a separate dispatch.

1. [Recovery](references/recovery.md) — Check completion, permission, prior failures and the next verifiable action first.
2. [Product](references/product.md) — Identify affected users and commitments.
3. [Engineering](references/engineering.md) — Test the invariant and a counterexample.
4. [Visual](references/visual.md) and [video](references/video.md) — Check supplied regions, frames and time windows.
5. [Audio](references/audio.md) — Align audible events with the same source clock.
6. [Teaching](references/teach.md) — When learning matters, plan a fresh transfer check.

For example, for a late tutorial cue, compare frame and sound timestamps against the expected behavior, then test the fix on a second cue. Without media, report the missing evidence if it matters. Do not capture, transmit or fabricate observations. Skip irrelevant actions and avoid a checklist in the answer.

## Choose the decision

Luna owns investigation, implementation, testing and delivery. Map each requested outcome to an observation that proves it on the intended version. Respect priority and tie breaks. Check permissions, pauses and inherited failures first. Save the last passing baseline. Before expensive work, try the cheapest local check that could invalidate the approach. Resolve facts locally and ask the user about missing intent only when necessary.

Identify decisions where a wrong choice could change acceptance. Compare consequence of error first, then number of dependent outcomes, uncertainty and cost of reversal. Break ties at the earliest decision that could invalidate downstream work. If the top decision lacks evidence, gather it before spending the consultation. Skip advice when local evidence settles every material decision.

For discretionary advice, identify two possible actions and the evidence that would change the choice. If both answers lead to the same action, stay local. If a known check decides between them, run it now. A passing launcher hash with an unverified running binary calls for checking the running binary directly.

Luna drafts the plan and writes the smallest test that could disprove it. Before changing behavior, compare the requested change with what callers rely on today. If a reference contradicts the request, isolate the smallest example and resolve which requirement governs. Astra cannot decide missing user intent.

Pick one question at the point where the answer would change the work. These are alternatives within the same allowance.

- **Before editing** — “Both [A] and [B] pass [check]. Given [caller behavior], what could silently change? Pick the safer approach and show one input with observable results for both.”
- **Before committing to a method** — “Given [constraints and tie breaks], should I use [A] or [B] for [outcome]? Show the smallest case where the choice matters and the expected result.”
- **When checks could give false confidence** — “Given [allowed changes], [actual results] and [unverified claim], what wrong result could still pass? Which observation would expose it?” Run known checks first. Never ask for approval of a known failure.
- **When stuck between causes** — “Should I change [X] or [Y] after [observations]? Give the cheapest experiment that separates [cause A] from [cause B] and predict each result.”

| Unresolved judgment | Ask Astra to decide | Luna checks locally |
|---|---|---|
| Goal | Which obligation could a plausible success miss? | Replay the actual user journey |
| Decomposition | Which prerequisite determines the work order? | Trace dependencies and isolate independent outputs |
| Method | Which technique satisfies the full objective? | Compare against a small independent solution including ties |
| Product | Which default protects existing commitments? | Replay old and new workflows |
| Architecture | Which boundary owns the invariant? | Trace producer through consumer including failure paths |
| Verification | What could still fail despite this focused test? | Write and run the test against baseline, repair and negative control |
| Diagnosis | Which experiment separates competing causes? | Reproduce the failure and vary one condition |
| Recovery | Which results must be invalidated? | Recheck affected dependents and preserve independent passes |
| Media | Which region or interval distinguishes interpretations? | Inspect original pixels, frames or audio at source time |
| Teaching | Which misconception blocks transfer? | Test a fresh case and a misleading lookalike |
| Delivery | Which claim still lacks decisive evidence? | Verify the final target, version and property |

## One consultation per task

Across guides, retries, subtasks and resumed sessions share **at most one consultation per task**. Carry available, spent or unknown in the handoff with sanitized receipt metadata. Reconcile prior attempts first. Treat unknown as spent unless independent evidence proves no dispatch. A new stage or failed check never resets the allowance.

For the chosen judgment give Astra the original objective, binding constraints, decisive and conflicting observations, open obligations and Luna's proposed approach. Ask one precise question requesting a choice, decisive reason, counterexample and observable test. Request no patch or final solution. Omit secrets and unrelated history. Never silently truncate conditions. If safe evidence is insufficient, continue locally.

Validate the exact packet and reviewed attachments with `amp validate --request -`. Correct local validation errors before sending. Only with authorization for all data and an enabled build use `amp run --provider codex --request -` with the same attachments. Keep subscription credentials separate from custom endpoints. Mark spent on dispatch or uncertain dispatch. Abstention, partial output and insufficient evidence end the consultation. Never retry automatically or add a final review call.

Apply the first matching row. A local action never spends the allowance.

| Condition | Action |
|---|---|
| Paused or complete | Stop |
| Spent or unknown | Diagnose locally |
| Missing input or permission | Gather authorized evidence locally |
| Required final judgment pending | Reserve for final judgment |
| Explicit authorized consultation | Consult once |
| Settled by evidence | Execute locally |
| Known deciding check | Run it and reassess |
| Available and material | Consult once |
| No material choice | Execute locally |

Reserve only while final evidence is still being gathered. Once ready, treat the required judgment as an explicit consultation. An explicitly requested judgment is an open outcome until addressed. After dispatch check the actual provider, served model, dispatch count, synthetic flag and status. Keep a sanitized receipt ID and the action taken. Report an Astra answer only for a completed, non-synthetic Astra response with one dispatch and usable advice. Record uncertain dispatch, abstention or other failures separately. Never present a local decision as Astra advice.

## Execute and reopen

Luna implements the decision. Test advice against independent evidence and reject conflicting or unauthorized actions. Reopen a decision on contradictory evidence, regression of a prior pass or unresolved acceptance. Reapply the selection rule only with an available allowance. Otherwise diagnose locally. Isolate the smallest counterexample, repair the failed method and retest changed outputs and their dependents. Compare independent passes with the saved baseline. Preserve user edits.

For each actionable recommendation, perform the next authorized check and record one disposition in the working context. Mark it verified with the observed result, a justified exception with contrary evidence or a concrete boundary, or pending. A plan or status update leaves it pending. A justified exception can close a recommendation while delivery remains open. Continue independent authorized work and preserve pending outcomes in handoffs.

Include the method, outstanding checks and consultation status in the handoff. Reconcile live jobs, changed versions and the user's latest instructions before resuming. Record only sanitized checks and receipt metadata. Never log conversations, secrets or private artifacts.

## Blocking recovery gate

An inherited or new evidence-free timeout or two same-cause failures on runnable work block another broad attempt. Identify the failed assumption and execute a smaller discriminating check first. After an identity timeout verify the intended target directly. After a repair retest the known failure. Source edits alone cannot discharge the gate.

For shell-executable broad QA after this trigger, use the native guard from the project directory. Supply trusted, authorized argument arrays. The preflight must exit nonzero when the prerequisite fails.

```sh
echo '{"preflight":["python","qa.py","identity"],"broad":["python","qa.py","full"]}' | amp guard --request - --timeout 60
```

The timeout applies to each command. The guard enforces order, not relevance. If the guard is unavailable, leave broad execution blocked. The [legacy wrapper](scripts/recovery_gate.py) requires the same CLI. For UI tools explicitly verify the prerequisite before proceeding. If preflight fails, change the diagnostic and reconcile any surviving jobs before retrying. Record failed assumption, changed action, expected evidence and actual result in one line.

## Deliver

Reconcile every outcome against its target, version and requested property. Reopen affected claims after changes. Check the final artifact independently of any review judgment. Resume actionable work on CONTINUE. Stop on verified completion, a user stop or an evidenced blocker with no authorized path left. Distinguish an accepted handoff from completed delivery.

For code, check edit scope, syntax, the focused regression and affected existing tests on the final version. If every candidate fails a required check, hold release and continue authorized repairs. A reviewer’s preference cannot waive a failure.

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
  "operation": "decide",
  "goal": "Which migration preserves compatibility? Give the reason, a counterexample and a test.",
  "evidence": ["Luna proposes extending v1. Existing readers reject unknown fields."],
  "constraints": [
    "Existing readers must keep working."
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
