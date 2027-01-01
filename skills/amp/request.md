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


## One invocation, one answer

This section applies only during substantive decision work. Skip it for direct answers, bounded lookups and scheduled Watch. Reconcile overlapping triggers for the same decision before dispatch. Use one authorized consultation at most for that decision on unchanged evidence, preserving distinct required checks and reservations.

Load relevant guides only. Reassess relevance on new evidence. Combine applicable findings in one response. Never ask the user to choose a specialty. Honor a user pause across the task. Missing permission blocks only the affected actions. Continue independent authorized checks and verify affected prerequisites. Treat each sample as an example, never as a separate dispatch.

1. [Recovery](references/RECOVERY.md) — Check completion, permission, prior failures and the next verifiable action first.
2. [Product](references/product.md) — Identify affected users and commitments.
3. [Engineering](references/engineering.md) — Test the invariant and a counterexample.
4. [Visual](references/visual.md) and [video](references/video.md) — Check supplied regions, frames and time windows.
5. [Audio](references/audio.md) — Align audible events with the same source clock.
6. [Teaching](references/teach.md) — When learning matters, plan a fresh transfer check.

For example, for a late tutorial cue, compare frame and sound timestamps against the expected behavior, then test the fix on a second cue. Without media, report the missing evidence if it matters. Do not capture, transmit or fabricate observations. Skip irrelevant actions and avoid a checklist in the answer.


Before any authorized consultation follow these steps.

1. Use numbered markers `consultation.01.once` through `consultation.20.once` beside `SCRATCH.md` and `consultation.final.once` for a requested review. Count legacy `consultation.once` against its original purpose. Reconcile markers and receipts with scratch and any journal on resume. Count each receipt once. Missing handoff evidence or an unmatched intent blocks dispatch. Never delete or switch the marker to retry. Never infer availability from an empty usage list.
2. Check `amp config resolve --operation OP --tier TIER` for the actual operation. Replace TIER with routine or strong. `provider_enabled` describes build support only. It does not establish credentials, permission or service availability. Resolve conflicts with the authorized provider and model before sending. Use a stable, private copy of reviewed inputs. Run `amp validate --request - --review --tier TIER --model MODEL` with all reviewed `--attach` arguments. Confirm the returned model and keep `review_sha256` locally.
3. Only with permission for all data and an enabled build use `amp run --provider advisor --tier TIER --request - --model MODEL --review-sha256 HASH --once FILE`. Replace MODEL, HASH and FILE with that same authorized model, fingerprint and marker path. Pass the parsed review_sha256 variable directly after checking 64 lowercase hex characters. Supply the same packet, profile and ordered attachments. With an active journal add `--journal JOURNAL` and add `--final-review` only when `next.final_review` is true. The CLI records intent before sending. A mismatch requires inspecting the changed inputs and validating again. Keep subscription credentials separate from custom endpoints.
4. Mark spent on dispatch or uncertain dispatch for that slot only. Stop further calls on unknown state. With a journal check `consultation.remaining` for ordinary calls even when reserved. Preserve unknown when the outcome is uncertain. Abstention, partial output and insufficient evidence end the consultation. Never retry automatically or add a second review call.


## Choose the consultation tier

Use `--tier strong` for consequential judgments. Use `--tier routine` only for simple checks. Before validation include this constraint for Astra decisions unless a specialized response format is required.

> Return only a JSON object in contribution.text with short string fields direction, reason, constraints, acceptance, revisit_if. Omit secrets and raw inputs.

Defaults are Codex Sol 6.2 medium and Astra 6.3 medium. Apply this routing to general consultations throughout the guide. Explicit Astra requests, creative gates and reserved Astra reviews still require verified Astra. Report the actual model.

Resolve the tier before sending. Process variables and the home `~/.env` can set PROVIDER, MODEL, EFFORT, BASE_URL and API_KEY independently with `AMP_ROUTINE_` or `AMP_STRONG_` prefixes. External tiers are text only. Confirm permission for the destination and data. Use the same tier during validation and dispatch. The diagnostic helper accepts `--tier strong`. Both tiers share the allowance and one-use markers. Never retry automatically on another tier.


## Choose the decision

For an opt-in five-concern checkpoint, use the local
[checkpoint policy](references/checkpoints.md) with
`workspace.py TASK --checkpoint --policy PATH`. Verify the evidence and
receipt provenance before supplying the packet.

For delegated execution, Luna owns assigned investigation, implementation, testing and delivery. Map each requested outcome to an observation that proves it on the intended version. Respect priority and tie breaks. Check permissions, pauses and inherited failures first. Save the last passing baseline. Before expensive work, try the cheapest local check that could invalidate the approach. Resolve facts locally and ask the user about missing intent only when necessary.

Identify decisions where a wrong choice could change acceptance. Compare consequence of error first, then number of dependent outcomes, uncertainty and cost of reversal. Break ties at the earliest decision that could invalidate downstream work. If the top decision lacks evidence, gather it before spending the consultation. Skip advice when local evidence settles every material decision.

For discretionary advice, identify two possible actions and the evidence that would change the choice. If both answers lead to the same action, stay local. If a known check decides between them, run it now. A passing launcher hash with an unverified running binary calls for checking the running binary directly.

The task owner drafts the plan and writes the smallest test that could disprove it. Before changing behavior, compare the requested change with what callers rely on today. If a reference contradicts the request, isolate the smallest example and resolve which requirement governs. Astra cannot decide missing user intent.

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


Give Astra the original objective, binding constraints, decisive and conflicting observations, open obligations and Luna's proposed approach. Use `ask` for a diagnostic question, counterexample or predicted test results. Use `decide` only for an option ID and optionally one line of reasoning. Request no patch or final solution. Omit secrets and unrelated history. Never silently truncate conditions. If safe evidence is insufficient, continue locally.


An explicitly requested judgment stays open until addressed. Check the actual provider, served model, dispatch count, synthetic flag and status. Keep a sanitized receipt ID and the action taken. Report an Astra answer only for a completed, non-synthetic Astra response with one dispatch, the pinned model and usable advice. With a journal, append `{"kind":"reviewed","receipt":"ID"}` as the next numbered event only after independently checking the reserved review. Record uncertain dispatch, abstention or other failures separately. Never present a local decision as Astra advice.

## Consultation budget

Send the minimum authorized evidence. Require a matching one-use marker, verified non-synthetic receipt and correct served model before relying on advice. Never retry a dispatch automatically. Include the task ID, receipts and any allowance reserved, spent or unknown in the handoff. Count uncertain attempts as spent until reconciled.

For audited work, link each strong receipt to a checked outcome outside `## Outcomes` in scratch. Use `- ASTRA {"receipt_id":"ID","action":"What changed","outcome":"Exact outcome label"}`. Include `direction` if structured guidance is absent and document any departure with `exception` and `reason`.

Use `python -I -B scripts/auto_amp.py --budget PATH_TO_SCRATCH` from the skill directory to count matched receipts offline. This reports the ledger only. Check reservations, journal state and authority separately.

## Dispatch priority

Apply the first matching row to a proposed consultation within scope.

| Condition | Action |
|---|---|
| Paused or complete | Stop |
| Essential user decision missing | Ask the user |
| Spent or unknown | Diagnose locally |
| Missing input or permission | Gather authorized evidence locally |
| Required final judgment ready | Consult once |
| Explicit authorized consultation | Consult once |
| Settled by evidence | Execute locally |
| Known deciding check | Run it and reassess |
| Risk controlled by a reversible approach | Execute locally |
| Consultation would not improve the decision | Execute locally |
| Unresolved consequential choice | Consult once |
| No material choice | Execute locally |
