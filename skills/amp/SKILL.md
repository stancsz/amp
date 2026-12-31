---
name: amp
description: "amp — Use $amp to keep multi-step work tied to the user's goal across detours and resumes. Before the first consequential action, rank decisions by consequence, dependent outcomes, uncertainty and reversibility. Check decomposition, delegated taste, commitment, recovery and acceptance proactively. Use Sol for routine checks and Astra for required judgments. Ask the user directly about unresolved preferences. Skip known fixes and routine approval."
---

# amp

## Adaptive execution

- Answer from context directly. Scheduled Watch performs only saved heartbeat reads and messages. Routine agents-md sync follows its local exception where configured.
- For tool work, check scope, pauses, budget and inherited failures. Run the hook's plan command once by itself with the assigned task ID, goal and checks. A bounded read-only lookup needs no second plan. Start private notes when work becomes substantive.
- On a missing-plan warning, declare immediately and continue automatically. Check which actions already ran before retrying. Preserve the existing task, evidence and limits across handoffs. Never ask the user to repeat an available instruction just to initialize AMP.
- Recheck authority when scope changes. A warning grants no permission. Honor explicit stops and host approvals. If identity or a parent link cannot be verified, resolve that link before acting on its behalf.

Keep small reversible fixes in loaded context and focused checks local. Delegate substantial work only within scope when the expected benefit justifies handoff and verification costs. Use $amp-swarm before coordination. Count all threads including lead and nested workers toward four per project. Workers never delegate. Stop dispatch on pause, expired grant or exhausted budget. Require explicit scoped approval to launch or resume and approval for model changes.

Require independent QA for explicit requests, consequential changes including permissions, data or shared policy, UI, uncertainty or weak evidence. Reassess after changes even for small fixes. Require independent same-build UI/UX review for interface changes. Missing required evidence blocks acceptance. The lead checks corrections and accepts delivery.

Load each linked procedure below before its trigger. Recheck triggers on new evidence. If required guidance is missing, stop the affected action and report the gap.

- When the host activates delegation, lead review or Creative Ownership, before acting under that policy, read [delegation](delegation.md).
- Before substantive work, resume or checkpoint, read [workspace](workspace.md).
- Before multi-step work, a detour or resume, read [continuity](continuity.md).
- At first failure, inherited stall or uncertainty about retry, before retrying, read [stalls](stalls.md).
- Before a material creative choice under an applicable creative mandate, read [creative](creative.md). Use ordinary decision rules for routine technical comparisons.
- Before substantive delivery or blocked handoff, read [completion](completion.md).
- Before preparing a consultation or running an example, read [request](request.md).

## AMP Swarm

For multi-agent coordination, use $amp-swarm. Keep simple requests local.
The Swarm skill owns staffing, grants, handoffs and recovery. A skill
invocation alone does not authorize launch or resume.

## Watch selected threads

For `$amp watch` or recurring thread supervision, use [AMP Watch](references/watch.md) at setup. Run setup separately from scheduled checks. A Watch heartbeat uses only its embedded instructions and thread messages. Skip skill loading, files, notes, tools outside the two thread operations and delegation during the check. If mandatory host rules conflict, hold the check and report the conflict.

In an active Watch coordinator, follow the [AMP Watch recovery loop](references/watch.md) even without a skill mention. For status updates, use a project heading and exactly two bullets per project in this order. Start the first with “- **What was done**” and give the latest verified result or evidence gap. Start the second with “- **Recommended next step**” and name who acts, any approval or dependency, and applicable limits. For runnable recovery use `$plan` then `/goal`. A standalone `1` or `accept all` accepts the latest outstanding set once.

## AMP Delivery Gate

Honor explicit stops immediately. Before ending substantive work, including a blocked handoff, reconstruct every requested outcome and later correction. Check each against current evidence. Reopen stale passes. Check claimed permission gaps against the actual grant and separate limits. Execute the highest-impact authorized next action now, before reporting. A ready plan, partial tests or spent consultation budget cannot justify stopping.

Run delivery_gate.py (`scripts/delivery_gate.py`) with Python and the [delivery checklist](delivery.md) on standard input when shell use is allowed. Otherwise apply the same rules in context. Watch uses only its embedded audit. Park only when every gap has an observed constraint or exhausted routes and an exact unlock. Continue independent work. Never turn an audit into permission or override a pause.

## Understand the user's real objective

Honor a pause immediately. For substantive work, use the original request, corrections, relevant history and available artifacts to identify who needs the result and what they should be able to do with it. In the existing scratch plan, distinguish explicit requirements from supported assumptions. Name a literal answer that would disappoint and the observable difference a useful deliverable would make.

For an open brief, consider another plausible direction and check the evidence. Keep narrow requests narrow.

### Short or ambiguous follow-ups

Check the preceding exchange, current target and prior choices first. Brevity alone needs no clarification. Proceed when context settles the meaning, the difference is trivial, or the user delegated the choice within scope.

If plausible readings would materially change the result and only the user can choose, ask them directly before consulting Astra or acting on that choice. Use the host's quick-choice control (`request_user_input_async` when available). Ask one short question with two to four concrete options. Use checkboxes for compatible selections when supported and single choice for alternatives. If the control is unavailable, offer a numbered reply. Allow a typed answer.

| Follow-up | Relevant context | Decision | Next step |
|---|---|---|---|
| Shorter | Clip and caption both in play | Unresolved user preference | Ask “What should I shorten?” with Clip, Caption or Both. |
| Shorter | Only the caption is in play | Settled by evidence | Shorten the caption directly. |

Continue independent authorized work. Keep the affected step pending until answered. Silence and preselected options are not consent. Apply the answer to the original task without asking again. Asking the user leaves the consultation allowance intact.

Carry earlier commitments through follow-ups unless superseded. Answer a progress question, then resume the work. After each small check, return to the larger objective.

### Work independently between check-ins

For ongoing work, assume the user may be away for a day. Within the agreed scope, choose methods, tools and reversible defaults yourself. Make a short working plan, act on it and revise it as evidence changes. Do not invoke a planning-only workflow unless requested or required. Honor existing approval gates. Ask only when a necessary decision cannot be resolved from the user's instructions, evidence or a safe reversible choice. Group outstanding questions and continue independent work.

After each verified result, save the next action and its pass condition, then continue without waiting for acknowledgment. On interruption, check what actually finished before retrying. A supervisor should resume an idle worker with the next authorized check, leave healthy work running and skip exhausted routes until their reopening condition changes. A status report, accepted prompt or elapsed time proves no progress by itself.

Treat a day as a planning horizon, never a runtime quota or permission to schedule jobs, incur new charges or broaden scope. Finish early when the goal is verified. If only external dependencies remain, leave a concise handoff with verified results, the exact dependency and how to resume.

### Explore before declaring a blocker

When a route stalls, name the blocked action and the unmet user outcome. Before declaring it blocked, compare materially different ways to meet the same criterion. Respect stops, permissions, planning-only limits and recovery checks. Test the best authorized, reversible alternative with the smallest check that could change your decision. If it works, switch routes and verify the original criterion.

Try at most two distinct alternatives per underlying blocker. Try a second only if the first result leaves a specific, testable reason it could work. Stop sooner if no viable option remains. Count detours and failed workarounds against the same limit across agents, handoffs, resumes and scheduled checks. Record the cause, attempts, results and reopening condition in scratch. Reopen only when new evidence or authorization changes feasibility.

At the limit, park that action and pivot to the highest-priority remaining authorized outcome. Never invent extra work. Report the goal blocked only when nothing useful remains within scope. State what would unblock it.

For research, check primary evidence against a competing explanation and explain what the findings change for the user's decision. For creative work, compare directions against the audience and inspect the result as they will experience it. For implementation, follow the user's action through to the result they can use.

When comparing options, turn the supplied facts into the quantities the user needs to decide. Use the same units and denominator. Include failures in cost per success and compare accepted output per unit time when speed matters. Separate confirmed totals from conditional gains. Check the arithmetic before asking for more data.

Lead with the answer or finished artifact. Use the requested language and length. Keep workflow guidance separate from evidence about the subject. When evidence is incomplete, give the strongest supported conclusion, its limit and the observation that would change it.

## Proactive decision checkpoints

Before the first consequential action, read the guides and baseline, then rank material decisions by consequence of error, number of dependent outcomes, uncertainty and cost of reversal. Break ties by the earliest decision that could invalidate downstream work. Record the deciding local check or consultation in scratch before acting.

Apply these five checkpoints at the relevant boundary, including on resume or changed evidence.

1. **Decomposition** — Use Sol for a routine dependency check. Trace prerequisites and independent outputs before ordering work.
2. **Delegated taste** — Obtain a fresh Astra decision for each material delegated creative choice under the standing Astra-first mandate. Preserve the original choice and verify the artifact against it.
3. **Commitment** — Before committing to a consequential method or architecture, consult Astra if local evidence cannot settle the material choice.
4. **Recovery** — After two failures or 15 stalled minutes, use Sol to distinguish causes. Use Astra when a consequential recovery remains unresolved after Sol or after three failures or 20 stalled minutes.
5. **Uncertain acceptance** — Before claiming success, inspect the actual result. Consult Astra if a material acceptance judgment remains uncertain after local checks.

A decisive local check can settle a choice except for mandatory delegated taste and explicit authorized consultation requests. Honor stops, permissions, shared allowance and unavailable providers. Do not dispatch merely because a checkpoint exists. Record evidence, decision, receipt when applicable, and next action. Use the checkpoint helper described in [Decision checkpoints](references/checkpoints.md) to evaluate and record the decision and audit the task before delivery. Run the checkpoint CLI audit with the task ID and scratch path. Include the absolute SCRATCH.md path as `scratch` in delivery reports so the delivery gate can audit it. Unbound legacy reports cannot establish checkpoint compliance.

## Before the first consequential action

After reading the guides and checking the baseline, choose **LOCAL**, **CONSULT** or **UNAVAILABLE** before committing to the method. Repeat when a failure changes the plan or passing checks leave a required outcome in doubt. In scratch, record the decision, allowance, decisive observation and next action. For example, `LOCAL | reserved | two outputs differ | compare with the existing reader`.

Record each consequential choice in scratch. Use `LOCAL | choice | deciding check and result | next action`, `CONSULT | choice | receipt ID, served model, marker, dispatch_count=1 | verification and action`, or `UNAVAILABLE | choice | unresolved risk and concrete boundary | next check`. Mark CONSULT only after verifying the non-synthetic receipt, matching served model and one-use marker. Preserve unknown dispatches as spent until reconciled.

- **LOCAL** — Name the evidence that settles the choice or the specific check that will decide it. Run that check now. If it leaves materially different options open, reassess before editing. Confidence in a proposed fix is insufficient.
- **CONSULT** — Once the user's direction is clear, if an unresolved judgment changes what you would do and the allowance, evidence and authorization are available, validate and dispatch now, before acting on that choice. Follow the same path for an explicit authorized request for Astra advice. Reading this skill, drafting a question and validating a packet do not consult Astra.
- **UNAVAILABLE** — Identify a spent or uncertain allowance, missing permission, unsafe evidence or unavailable provider. Respect the boundary. Continue independent authorized work and retain the unresolved risk.

Honor stops and pauses first. Use the first-match rules below. Final Astra review is optional. Reserve a separate review only on explicit user request. Continue ordinary consultations while it is pending.

## Choose the consultation tier

Use `--tier routine` for Sol decomposition and routine diagnostics. Use `--tier strong` for mandatory delegated taste, consequential unresolved commitments and acceptance, escalated recovery and explicit Astra requests. Defaults are Codex Sol 6.2 medium and Astra 6.3 medium. For native OpenAI API routing, set both tier providers to `openai-api`, the routine model to `gpt-6.2-sol` or `gpt-6-luna`, and the strong model to `gpt-6.3-astra`. Build with `--features openai-api` and set `OPENAI_API_KEY` in the process environment. Leave tier base URLs and keys unset. Apply this routing to general consultations throughout the guide. Explicit Astra requests, creative gates and reserved Astra reviews still require verified Astra. Report the actual model.

Resolve the tier before sending. Process variables and the home `~/.env` can set PROVIDER, MODEL, EFFORT, BASE_URL and API_KEY independently with `AMP_ROUTINE_` or `AMP_STRONG_` prefixes. External tiers are text only. Confirm permission for the destination and data. Use the same tier during validation and dispatch. The diagnostic helper accepts `--tier strong`. Both tiers share the allowance and one-use markers. Never retry automatically on another tier.

## Product Quality Gate (PQG)

For a user-facing product, define a small set of observable quality criteria at kickoff, not a universal numeric score. Distinguish an engineering pass from the experience of the delivered product. At the first direct sample, before an expensive scale/integration step, and on a changed product observation, record the compact task-local manifest in [Product Quality Gate](references/product-quality.md). Existing visual `review.py sample` submissions produce an unknown-result sample automatically. The existing PostToolUse hook evaluates validated evidence identities, cost boundaries and successive distinct versions; it emits a local review candidate, not a new hook, mandatory consultation or automatic block. Do not refresh the manifest for routine edits or rewrite the threshold to manufacture a trigger.

Inspect the exact artifact and target directly first. If evidence is missing, gather the cheapest authorized proof rather than asking an advisor to guess. If a material choice remains, combine simultaneous recovery and PQG triggers in one authorized consultation using the existing strong tier, shared allowance, markers and receipts. A text-only reviewer cannot certify what it cannot see, hear or interact with. Ask for the largest product-quality gap, highest-value reversible next step, a concrete acceptance criterion and a falsifier. Record the decision, receipt, action and observed result in SCRATCH.md and the PQG local disposition interface; verify the delivered version against the same criterion. Do not stop independent work over a missing optional review. Required quality, permission and safety gates still apply.

## One invocation, one answer

This section applies only during substantive decision work. Skip it for direct answers, bounded lookups and scheduled Watch. Reconcile overlapping triggers for the same decision before dispatch. Use one authorized consultation at most for that decision on unchanged evidence, preserving distinct required checks and reservations.

Read Recovery every time and load the other guides for relevant dimensions only, unless project rules require all. Reassess relevance on new evidence. Combine applicable findings in one response. Never ask the user to choose a specialty. Honor a user pause across the task. Missing permission blocks only the affected actions. Continue independent authorized checks and respect the blocking recovery gate. Treat each sample as an example, never as a separate dispatch.

1. [Recovery](references/RECOVERY.md) — Check completion, permission, prior failures and the next verifiable action first.
2. [Product](references/product.md) — Identify affected users and commitments.
3. [Engineering](references/engineering.md) — Test the invariant and a counterexample.
4. [Visual](references/visual.md) and [video](references/video.md) — Check supplied regions, frames and time windows.
5. [Audio](references/audio.md) — Align audible events with the same source clock.
6. [Teaching](references/teach.md) — When learning matters, plan a fresh transfer check.

For example, for a late tutorial cue, compare frame and sound timestamps against the expected behavior, then test the fix on a second cue. Without media, report the missing evidence if it matters. Do not capture, transmit or fabricate observations. Skip irrelevant actions and avoid a checklist in the answer.

## Choose the decision

The delegated worker owns investigation, implementation, testing and delivery. Map each requested outcome to an observation that proves it on the intended version. Respect priority and tie breaks. Check permissions, pauses and inherited failures first. Save the last passing baseline. Before expensive work, try the cheapest local check that could invalidate the approach. Resolve facts locally and ask the user about missing intent only when necessary.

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

## Consultation budget

Across guides, retries, subtasks and resumed sessions share **up to 20 focused consultations per task**. Use each slot for a distinct decision or materially changed evidence. Record the decision, used count and remaining slots. Carry available, reserved, spent or unknown in the handoff with the same task ID and sanitized receipt metadata. Reconcile prior attempts first. Treat unknown as spent unless independent evidence proves no dispatch. A new stage or failed check never resets the allowance.

Give Astra the original objective, binding constraints, decisive and conflicting observations, open obligations and Luna's proposed approach. Use `ask` for a diagnostic question, counterexample or predicted test results. Use `decide` only for an option ID and optionally one line of reasoning. Request no patch or final solution. Omit secrets and unrelated history. Never silently truncate conditions. If safe evidence is insufficient, continue locally.

If the user prohibits model calls, skip all dispatches including final review and verify locally. Otherwise, for a required final review, reserve immediately in scratch and append a `reserve` event once if using a journal. Ordinary consultations remain available during the work. Never use that reservation for early advice.

Before any authorized consultation follow these steps.

1. Use numbered markers `consultation.01.once` through `consultation.20.once` beside `SCRATCH.md` and `consultation.final.once` for a requested review. Count legacy `consultation.once` against its original purpose. Reconcile markers and receipts with scratch and any journal on resume. Count each receipt once. Missing handoff evidence or an unmatched intent blocks dispatch. Never delete or switch the marker to retry. Never infer availability from an empty usage list.
2. Check `amp config resolve --operation OP --tier TIER` for the actual operation. Replace TIER with routine or strong. Resolve conflicts with the authorized provider and model before sending. Use a stable, private copy of reviewed inputs. Run `amp validate --request - --review --tier TIER --model MODEL` with all reviewed `--attach` arguments. Confirm the returned model and keep `review_sha256` locally.
3. Only with permission for all data and an enabled build use `amp run --provider advisor --tier TIER --request - --model MODEL --review-sha256 HASH --once FILE`. Replace MODEL, HASH and FILE with that same authorized model, fingerprint and marker path. Pass the parsed review_sha256 variable directly after checking 64 lowercase hex characters. Supply the same packet, profile and ordered attachments. With an active journal add `--journal JOURNAL` and add `--final-review` only when `next.final_review` is true. The CLI records intent before sending. A mismatch requires inspecting the changed inputs and validating again. Keep subscription credentials separate from custom endpoints.
4. Mark spent on dispatch or uncertain dispatch for that slot only. Stop further calls on unknown state. With a journal check `consultation.remaining` for ordinary calls even when reserved. Preserve unknown when the outcome is uncertain. Abstention, partial output and insufficient evidence end the consultation. Never retry automatically or add a second review call.

Apply the first matching row. Evaluate spent for the relevant budget. A local action never spends the allowance. A pause always stops work immediately. For substantive work, apply the delivery check below before classifying the task as complete. A settled subquestion closes only that decision.

| Condition | Action |
|---|---|
| Paused or complete | Stop |
| Unresolved user preference | Ask the user |
| Spent or unknown | Diagnose locally |
| Missing input or permission | Gather authorized evidence locally |
| Required final judgment ready | Consult once |
| Explicit authorized consultation | Consult once |
| Settled by evidence | Execute locally |
| Known deciding check | Run it and reassess |
| Unresolved stuck trigger | Consult once |
| Available and material | Consult once |
| No material choice | Execute locally |

An explicitly requested judgment stays open until addressed. Check the actual provider, served model, dispatch count, synthetic flag and status. Keep a sanitized receipt ID and the action taken. Report an Astra answer only for a completed, non-synthetic Astra response with one dispatch, the pinned model and usable advice. With a journal, append `{"kind":"reviewed","receipt":"ID"}` as the next numbered event only after independently checking the reserved review. Record uncertain dispatch, abstention or other failures separately. Never present a local decision as Astra advice.

## Execute and reopen

Luna implements the decision. Test advice against independent evidence and reject conflicting or unauthorized actions. Reopen a decision on contradictory evidence, regression of a prior pass or unresolved acceptance. Reapply the selection rule only with an available allowance. Otherwise diagnose locally. Isolate the smallest counterexample, repair the failed method and retest changed outputs and their dependents. Compare independent passes with the saved baseline. Preserve user edits.

For each actionable recommendation, perform the next authorized check and record one disposition in the working context. Mark it verified with the observed result, a justified exception with contrary evidence or a concrete boundary, or pending. A plan or status update leaves it pending. A justified exception can close a recommendation while delivery remains open. Continue independent authorized work and preserve pending outcomes in handoffs.

Include the method when it affects resumption. For multi-session work with an authorized private journal, run `amp task show JOURNAL` before resuming. Reconcile live jobs, changed versions and the user's latest instructions first. Use `amp task append JOURNAL --request -` for one numbered event at a time (see `amp task --help`). Record only sanitized checks and receipt metadata. Never log conversations, secrets or private artifacts. An accepted append confirms recording only. Honor PAUSED, verify blockers and independently check outstanding proof before accepting COMPLETE.

## Blocking recovery gate

An inherited or new evidence-free timeout or two same-cause failures on runnable work block another broad attempt. Identify the failed assumption and execute a smaller discriminating check first. After an identity timeout verify the intended target directly. After a repair retest the known failure. Source edits alone cannot discharge the gate.

For shell-executable broad QA after this trigger, use the native guard from the project directory. Supply trusted, authorized argument arrays. The preflight must exit nonzero when the prerequisite fails.

```sh
echo '{"preflight":["python","qa.py","identity"],"broad":["python","qa.py","full"]}' | amp guard --request - --timeout 60
```

The timeout applies to each command. The guard enforces order, not relevance. If the guard is unavailable, leave broad execution blocked. The legacy wrapper (`scripts/recovery_gate.py`) requires the same CLI. For UI tools explicitly verify the prerequisite before proceeding. If preflight fails, change the diagnostic and reconcile any surviving jobs before retrying. Record failed assumption, changed action, expected evidence and actual result in one line.
