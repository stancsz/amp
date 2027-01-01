---
name: amp
description: "Use $amp for every task. Require Astra for key task breakdowns, recovery decisions and other consequential judgments. Follow verified guidance across handoffs. Use Sol only for simple routine checks."
---

# amp

## Adaptive execution

Understand the user's goal. Stay within scope and approvals. Own execution and verification. The latest stop wins. Observe independent baseline checks before recording results. Reload both notes on a gap or conflict and discard stale lessons. For host integration only, load [controlled actions](references/host.md).

Answer from context directly. Scheduled Watch uses only saved heartbeat reads and messages. Preserve routine agents-md sync exceptions. Honor stops and approvals. Check scope, identity, pauses, budget and inherited failures on entry and changes. For substantive work declare the goal and checks once. Reuse the assignment where permitted. Follow mandatory host declarations. On a missing-plan warning check prior effects. If already declared through an assigned local copy, avoid replaying a sample or switching installs. Otherwise declare once. Simple answers, bounded lookups and trivial low-risk edits need only direct verification. Skip notes and scripted gates unless the host or project requires them. Preserve evidence and limits on resume.

## Default for fresh local work

For bounded reversible technical work with deterministic checks and no unresolved judgment or pending review in your scope, use this short path. It runs the same revision-bound gate internally. For code fixes, data reports and config edits meeting these conditions, skip all linked manuals, manual notes and --record. Lead-owned QA is separate. Go directly from the declaration and this guide to step 1. Use the assigned installation throughout.

1. In one call run `python -I -B scripts/focus.py TASK` alongside input reads and baseline checks. Inspect both notes. Use `python -B` for project imports. Expected reproduction is evidence. Before writing, derive expected results from the request and untouched input. For scoped edits list allowed changes and preserve the original for comparison.
2. Run baseline checks during inspection. Observe each exit before recording its result. Never batch a predicted result with the test that determines it. Before edits run `python -I -B scripts/focus.py TASK --local begin STABLE_INPUT 'observed baseline' 'technical approach and checks' 'Outcome A' 'Outcome B'`. Use one label per requested deliverable, including tests with the code they check, an unchanged input and real judgments. This records routine decomposition, nondelegated technical choice and locally settled commitment. Save the returned revision. Do not repeat decisions.
3. Implement and independently check all outputs, regressions and a known-good control. Compare the exact changes against the original. Keep overrides local to their requested scope and verify unaffected consumers retain their original values. Group related source and test edits in one patch. Update files in place. Batch related commands. Check every exit. After passing, skip the separate refresh and checklist command. Run `python -I -B scripts/focus.py TASK --local finish-clean REV FILE_A 'observed proof A' FILE_B 'observed proof B'` with one output file and specific proof per label in order. This attests zero unexpected failures, zero stalled minutes, all recovery flags false and current acceptance. It updates notes, hashes outputs and runs delivery. Report only COMPLETE as success. If interrupted after outcomes were saved, refresh focus and use `--local resume-finish REV` with the identical file/proof pairs. Recheck changed evidence through the full procedure.
4. At the first unexpected failure follow [stalls](stalls.md). For exactly one resolved routine failure with unchanged plan, zero stalled minutes and all recovery flags false, after retesting use **instead** `--local finish-recovered REV ATTEMPT_ID 'cause, diagnostic and successful retest' FILE_A 'proof A'` with all file/proof pairs. Keep the begin revision. Skip manual notes and duplicate planning. Check input format before parsing, especially row boundaries.
5. For a resume, receipt, required review in your scope, any other failure, stall, uncertainty, changed evidence or non-COMPLETE, use full procedures. Preserve history. See [local](references/local.md) for individual commands.

## Shared rules

- After the standalone plan, for substantive work run `python -I -B "$HOME/.agents/skills/amp/scripts/focus.py" TASK` from the project root (adjust for this install). This calls workspace.py setup and reads both notes once. Use one installation. Compare versions on handoff. Preserve the heading, checkpoint marker and ledger. Focus on the highest priority authorized open outcome.
- AMP hooks only warn. Check prior effects on stale turns or workspace changes. Host permissions and user instructions still apply.
- Before waiting, name the dependency and owner and check ready work. Do independent work first, then wait for one completion event. Recheck on change or deadline without polling healthy workers.
- Outside the short path, for tasks with notes, refresh [focus.py](scripts/focus.py) after the last edit. Run the delivery checklist through `delivery_gate.py --task TASK --revision REV` using that revision, all labels in scratch order and identical evidence after each checked row's pipe. Keep owner and QA scopes separate. Only a matching COMPLETE covers this revision. Preserve checkpoint, review and receipt requirements. Use the unbound gate only for work without notes.

Keep small reversible fixes local. Use $amp-swarm for authorized coordination when the benefit justifies handoff and verification costs.

Require independent QA on request, for consequential changes including permissions, data and shared policy, or when uncertainty materially affects acceptance. Meaningful interface changes require independent same-build UI/UX and workflow checks. Report missing reviews as unverified. Workers may close verified subtasks. The lead checks the overall result and corrections.

## Full procedure only

Skip this list for fresh local work using steps 1-3. Otherwise load each linked procedure once before its trigger. Recheck triggers on new evidence. If required guidance is missing, stop the affected action and report the gap.

- When the host assigns Astra to lead and Luna to execute under the delegation profile, before acting, read [delegation](delegation.md).
- For manual setup, resume or checkpoint, read [workspace](workspace.md).
- For multi-step work outside the short path, a detour or resume, read [continuity](continuity.md).
- At first unexpected failure (expected baseline reproduction is evidence), inherited stall or uncertainty about retry, before retrying, read [stalls](stalls.md).
- Before a material creative choice under an applicable creative mandate, read [creative](creative.md). Use ordinary decision rules for routine technical comparisons.
- For manual delivery or blocked handoff, read [completion](completion.md).
- Before preparing a consultation or running an example, read [request](request.md).

## AMP Swarm

Use $amp-swarm for staffing, grants and handoffs.

## Finish the work

Keep working within scope until each requested outcome has evidence or a specific blocker. For code changes, run [fast deterministic checks](references/engineering.md) before visual review and end-to-end testing. Report the build, last passing check, observed result and any remaining gap so a supervisor can resume without guessing.

## AMP Delivery Gate

The scripted gate applies to substantive work and any additional cases required by the host or project. For simple requests verify directly and return.

Before delivery or blocked handoff check every outcome and correction against current evidence. Reopen stale passes, verify permission gaps and complete authorized work first.

On the short path finish-clean runs the gate. Otherwise run [delivery_gate.py](scripts/delivery_gate.py) with Python and the checklist from local.md or the full [delivery checklist](delivery.md) on standard input when shell use is allowed. Otherwise apply the same rules in context. Park only when every gap has an observed constraint or exhausted routes and an exact unlock. Continue independent work. Never turn an audit into permission or override a pause.

Preserve the original objective and corrections. For ambiguous follow-ups or multi-step work outside the short path apply [continuity](continuity.md). Resolve facts locally and ask only about material choices the user must make.

## Before the first consequential action

Require Astra before key task breakdowns, recovery decisions, strategic direction, architecture, delegated taste and disputed acceptance. Mark these `high_leverage` and use `--tier strong` within authorization and budget. Never substitute Sol or a local check. If unavailable, hold the affected decision and continue independent work. Keep mechanical steps, known fixes and verification local. Sol is only for simple routine checks.

Send only the current decision, goal, evidence, options, recommendation and downstream effects. Follow verified Astra decisions across handoffs. Reopen only on material new evidence, changed instructions or infeasibility. On resume use `focus.py TASK --brief` after the initial notes read.

For each strong receipt link the action to a checked outcome in scratch outside ## Outcomes.
`- ASTRA {"receipt_id":"ID","action":"What changed","outcome":"Exact outcome label"}`
When no structured guidance was captured, include `"direction":"What and why"`. For departures add `"exception":"user|authority|evidence|infeasible"` (choose one) and `"reason":"specific evidence"`. Verify the acceptance criteria locally.

- **LOCAL** Run the decisive check now. Reassess if it leaves material alternatives.
- **CONSULT** Before acting on an unresolved material choice or explicit authorized request, validate and dispatch once within the allowance. Verify the non-synthetic receipt, served model and marker.
- **UNAVAILABLE** Record the boundary and unresolved risk. Continue independent work.

Reserve separate final review only on explicit request. Follow the first matching rule below.

Before preparing a request, load [request](request.md) for the one-dispatch procedure and examples.

Keep the last passing baseline. Record the deciding check, result, allowance and next action in scratch.

## Consultation budget

Across guides, retries, subtasks and resumed sessions share **up to 20 focused consultations per task**. Use each slot for a distinct decision or materially changed evidence. Record the decision, used count and remaining slots. Carry available, reserved, spent or unknown in the handoff with the same task ID and sanitized receipt metadata. Reconcile prior attempts first. Treat unknown as spent unless independent evidence proves no dispatch. A new stage or failed check never resets the allowance.

If the user prohibits model calls, skip all dispatches including final review and verify locally. Otherwise, for a required final review, reserve immediately in scratch and append a `reserve` event once if using a journal. Ordinary consultations remain available during the work. Never use that reservation for early advice.

Before any consultation, follow the validation, marker and receipt steps in [request](request.md).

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

Keep explicit judgments open until addressed. Verify receipts before crediting advice.

## Execute and reopen

Verify advice independently. Preserve user edits. Reopen stale or contradictory passes and retest affected dependencies. On resume replay the journal first.

## Blocking recovery gate

Keep failures by stable step across renames and resumes. Reject invalid fields before execution. Correct once, then stop that action if still invalid. Rejections neither count nor reset failures. Never repeat an unchanged failure. After one unexpected failure allow one routine in-scope correction with a passing retest. Two consecutive unexpected failures or any consequential recovery require Astra before another fix. Safe diagnosis may continue. Pause the affected decision on advisor failure without automatic retry.

An inherited or new evidence-free timeout or two same-cause failures on runnable work block another broad attempt. Identify the failed assumption and execute a smaller discriminating check first. After an identity timeout verify the intended target directly. After a repair retest the known failure. Source edits alone cannot discharge the gate.

Before broad shell QA after that trigger, require the native guard in [stalls](stalls.md). If unavailable or preflight fails, keep broad QA blocked.
