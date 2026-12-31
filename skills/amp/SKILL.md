---
name: amp
description: "amp — Use $amp to keep multi-step work tied to the user's goal across detours and resumes. Before the first consequential action, rank decisions by consequence, dependent outcomes, uncertainty and reversibility. Check decomposition, delegated taste, commitment, recovery and acceptance proactively. Use Sol for routine checks and Astra for required judgments. Ask the user directly about unresolved preferences. Skip known fixes and routine approval."
---

# amp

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

## Optional Codex delegation

The main agent may be Astra or Luna. When Luna leads, follow AMP guidance and the same independent review, delegation and approval rules. Only the main agent may issue verdicts. Delegated workers and AMP advice cannot approve. When the host selects lead review, follow [lead review](review.md) alongside existing gates. The main agent owns judgment, creative direction, architecture and final acceptance. Delegated workers prepare evidence, implement and test. Initialize review before work, require sample approval before expansion and final approval for the delivered version. Solo and unconfigured workspaces retain their existing checks. Setup never authorizes a consultation.

When Creative Ownership is active, the main agent designs and writes every creative prompt. Record its version and acceptance criteria in private task notes. Delegated workers execute the approved text unchanged within scope, validate output and return the artifact, settings, version and evidence. If the provider requires a rewrite, stop that run and return the constraint to the main agent. After the main agent revises, repeat execution and verification. The main agent personally sees, hears or plays the relevant final result before accepting that version. Mark inaccessible experiences unverified. Never treat a worker check as creative approval.

## Set up the working files

During authorized global setup, merge the working-note instructions below into the host's global `AGENTS.md` once. Preserve existing rules and verify both filenames. Installation alone leaves global instructions unchanged. Follow this workflow whenever amp is active, even without global setup.

From the target project's root, the default installation works in PowerShell and POSIX shells. Replace the example task ID for each new task.

```sh
python "$HOME/.agents/skills/amp/scripts/workspace.py" 2026-12-20-export-check
```

At the start of substantive work, run the command above once. For other installations use `python "<amp-skill-dir>/scripts/workspace.py" <task-id>` from the project root. Substitute this skill's directory and a unique lowercase task slug such as `2026-12-20-export-check`. Reuse the slug on resume and include it in handoffs. The helper creates only missing notes under `.amp/private-notes/<project-id>/` by default and prints both paths. Set `AMP_NOTES_DIR` to override the base. Relative paths resolve from the project root. Legacy global notes remain untouched. Set the override to the original base to resume them. If Python is unavailable, use the same private layout manually with a stable workspace ID.

1. Before the first substantive action, read both files. Check relevant lessons against the current workspace. Write the goal, acceptance checks, first action and any lesson that changes the plan in `SCRATCH.md`. On resume, verify the last result and continue from the recorded next action.
2. Work from that plan. After a failed attempt, record what failed and the next distinguishing check before retrying. After Astra responds, summarize the suggested steps, mark each pending, then record the result or reason for rejection. Update progress and the next action when evidence changes the plan.
3. Before handoff or delivery, compare each acceptance check with observed results. Leave a concrete next action for unfinished work or summarize completion. Promote only reusable, verified findings into `MEMORY.md` with a date and evidence reference. Correct stale lessons and skip duplicate entries.

For example, if a test filter ran zero tests, record the failed filter and next check in scratch. Once the corrected filter runs the intended test, save the verified command and test name in memory if they will help future tasks. Exclude secrets, raw conversations and private artifacts.

The optional amp task journal is separate. Creating notes never creates a journal, authorizes a consultation or resets its allowance. Follow the journal replay rules below when applicable.

## Maintain the current project's working knowledge

Apply these soft word budgets in the project where the user is working. Use its private task scratch and project memory. For shared guides consider only the relevant existing repository skill and its recovery guide, respecting filename case and local instructions. Skip absent guides. Do not trim the installed amp bundle, unrelated skills or other projects. Review on schedule and whenever over budget. Count words approximately. Never truncate or block delivery to hit a number.

| Project file | Target | Soft cap | Review |
|---|---:|---:|---|
| SKILL.md | 1000 | 1500 | After behavior changes |
| SCRATCH.md | 300 | 600 | Each milestone |
| MEMORY.md | 500 | 1000 | Every five distinct completed tasks |
| RECOVERY.md | 300 | 500 | After recurring failures |

At milestones consolidate repeated attempts. Preserve intent, corrections, constraints, current bet, failed assumptions, verified results and evidence, pending advice, consultation state, open and blocked outcomes and next check. Compare against the request afterward and restore omissions. Leave journals, receipts, proofs and user-authored history intact.

At verified completion record the task ID once in private project memory. Check past review records to avoid recounting resumed tasks. At five distinct IDs revalidate lessons, merge duplicates, correct contradictions and archive the review date and covered IDs before clearing the tally. Retain each reusable lesson's condition, action, dated evidence and exception. Recheck before reuse.

When shared edits are in scope, promote verified transferable lessons into the relevant repository guide. Merge overlapping rules, move lengthy examples to references and keep recovery triggers, actions and exit conditions. Verify links and affected behavior. Otherwise retain the recommendation privately.

Append sanitized historical detail to private `archive/YYYY-MM.md` beside project memory with date, task ID and evidence references. Verify the saved entry before shortening active notes and leave a pointer. If saving fails or relevance is uncertain, keep the original. Never move unresolved commitments out of active notes.


## Zoom in and out without losing the mission

For multi-step work keep three short lines near the top of `SCRATCH.md`. Update them in place. Keep evidence history below. Only user direction changes the mission.

```md
Mission — Finance can reconcile all rows in both exports after restart.
Focus — Test whether wrapping the last label prevents PDF clipping on one page.
Return to — Reopen the saved PDF and compare every row with the source. CSV already verified on v1.
```

**Zoom in** before a detour. Which open outcome needs this step? What observation would change the next action? Save the parent check before descending. Skip the detour if its result would change nothing.

**Zoom out** as soon as a local check passes, a prediction fails, a new side issue appears, or work resumes. Do this even before the timed checkpoint. Reread the three lines against the latest request. What can the user do now? Run the parent check if possible. If the gap remains, compare another attempt with the best alternative. Keep the method only if evidence still favors it. Otherwise change the method or park the detour and name the next open outcome.

After two equivalent successful attempts leave the target unchanged and add no evidence, stop repeating the method. A test that rules out a cause or validates a control counts as progress. Leave pending work open. Choose a different check, predict its result and name a healthy control. Consult only if a consequential choice survives local checks.

For example, wrapping may fix the preview while the printed file still clips. Keep the PDF open on the list, inspect the print layout next and leave preview styling alone. If the fix changes shared export code, recheck the CSV too.

## Keep the mission visible

For long or multi-part work, keep the user's mission and constraints at the top of scratch. Under one `## Outcomes` heading write only one line per requested result, such as `- [ ] PDF opens after restart`. Add missing sections to older notes without replacing prior work. Keep routine tasks short.

1. The delegated worker gathers evidence and executes. **Amp reassesses value and selects the next delivery.** For every substantive task, compare the request and corrections with unique Outcomes labels at kickoff, resume, each delivery and before handoff. Include every commitment. Split large outcomes into independently useful results. Respect user order, dependencies and pauses.
   - Beside SCRATCH.md keep private JSON objects keyed by exact outcome text before the pipe. In candidates.json supply evidence for remaining work, e.g. `{"CSV":{"benefit":80,"effort":2,"basis":"80 of 100 affected rows, two minutes including verification","check":"Reopen and compare all 80 rows"}}`. Use comparable, nonoverlapping benefit units and positive effort including checks. Mark unavailable or lower mandatory phases with "blocked":true. Never invent numbers to fit 20/80.
   - In evidence.json record completed results, e.g. `{"CSV":{"inspected":"final export","observed":"80 rows match","why":"all requested rows present","files":{"/absolute/export.csv":"SHA256"}}}`. Use actual hashes from amp verify artifact at inspection. Include all file inputs. For external or changing state add "recheck" describing what to inspect again. Only pass --inspected-now "LABEL" after fresh success this checkpoint. Invalidate failed observations immediately.
   - Run the workspace command with --checkpoint at each point above and whenever evidence changes the choice. Exit 2 requires repair. Exit 1 lists reopen reasons. Uncheck affected rows and discard stale evidence. Supply missing estimates where supported. Execute only the one verifiable bet in priority.next and run its check. Never self-rank or queue follow-ups. After a failed check, supply the failure and a smaller diagnostic to amp before retrying. If none is ready, check for omitted authorized work and repair the checkpoint before declaring a blocker. Exit 0 still requires matching the original request.
   - Estimate effort in minutes including verification. On priority.split or a bet with several independently testable results, keep the parent open and blocked. Add small Outcomes rows, each with its own check, evidence basis and at most 20 minutes. Allocate benefit and effort once across children and the final integration check. Ask amp again. Unblock the parent only when its children pass, then verify the complete result separately.
   - Deliver each verified usable result promptly with evidence, refresh remaining inputs from actual effort and user benefit, then ask amp again. The estimated 20% effort / 80% value target never cancels remaining commitments. No extra provider calls.
2. Aim to deliver a verified increment every 10–20 minutes. Record the start and next checkpoint using a clock. Include verification in the budget. Ship sooner when ready. State the current bet, the smallest test, the predicted result and what would make you change course. At ten minutes inspect the actual result. If delivery looks unlikely by twenty, narrow the slice while preserving the full request. If still unverified at twenty, report the gap and next test, then continue. Never count elapsed time as progress.
3. Before scaling or repeating expensive work, compare the first sample or job result with the prediction. Keep, change or abandon the method and record why. If nothing changed, test a different assumption under the recovery gate. Preserve healthy jobs.
4. Test the slice as the user will use it. Fix required gaps. When the next optional improvement adds less value than the next unmet outcome, stop polishing. Save the verified version and share the usable result or path, proof and remaining gap in the conversation within permissions. Respect release requirements. A progress message alone is not a delivery.
5. At each milestone, after interruptions and before final delivery, reread the request and corrections. Compare them with the list, restore omissions and reopen affected results. Mark a proven result like `- [x] PDF opens after restart | reopened v2, 4 pages`. Move superseded items to history with the reason. Keep blocked items open.
6. Read the open outcomes directly in Markdown. When available, cross-check with the same workspace command plus `--remaining`. Exit 2 means repair the list, 1 lists open work and 0 still requires independent verification. Send updated evidence to amp for the next selection and continue immediately unless paused. Verify the complete original journey before finishing. Milestones never renew the consultation allowance.

### Work independently between check-ins

For ongoing work, assume the user may be away for a day. Within the agreed scope, choose methods, tools and reversible defaults yourself. Make a short working plan, act on it and revise it as evidence changes. Do not invoke a planning-only workflow unless requested or required. Honor existing approval gates. Ask only when a necessary decision cannot be resolved from the user's instructions, evidence or a safe reversible choice. Group outstanding questions and continue independent work.

After each verified result, save the next action and its pass condition, then continue without waiting for acknowledgment. On interruption, check what actually finished before retrying. A supervisor should resume an idle worker with the next authorized check, leave healthy work running and skip exhausted routes until their reopening condition changes. A status report, accepted prompt or elapsed time proves no progress by itself.

Treat a day as a planning horizon, never a runtime quota or permission to schedule jobs, incur new charges or broaden scope. Finish early when the goal is verified. If only external dependencies remain, leave a concise handoff with verified results, the exact dependency and how to resume.

### Explore before declaring a blocker

When a route stalls, name the blocked action and the unmet user outcome. Before declaring it blocked, compare materially different ways to meet the same criterion. Respect stops, permissions, planning-only limits and recovery checks. Test the best authorized, reversible alternative with the smallest check that could change your decision. If it works, switch routes and verify the original criterion.

Try at most two distinct alternatives per underlying blocker. Try a second only if the first result leaves a specific, testable reason it could work. Stop sooner if no viable option remains. Count detours and failed workarounds against the same limit across agents, handoffs, resumes and scheduled checks. Record the cause, attempts, results and reopening condition in scratch. Reopen only when new evidence or authorization changes feasibility.

At the limit, park that action and pivot to the highest-priority remaining authorized outcome. Never invent extra work. Report the goal blocked only when nothing useful remains within scope. State what would unblock it.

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

## When Luna gets stuck

### Automatic stall detection

The automatic handler requests the routine tier for diagnosis. Escalate consequential recovery to the strong tier when Sol fails to resolve it or the recovery threshold is reached. Verify the served model from the receipt.

Codex installation enables the Amp hooks by default. The installer registers SessionStart, UserPromptSubmit, SubagentStart, PreToolUse, PostToolUse and Stop. Use `--no-hook` to leave hook registration unchanged. The hooks provide context and detect relevant signals when Codex surfaces events. They cannot guarantee that an agent follows instructions. Review hook trust in Codex. For selected project scope, run `python skills/amp/scripts/install_hook.py --mode selected --project-root PATH` from the checkout. Add `--project-cwd PATH` for each permitted nested directory. Use absolute paths to existing directories. Choose `--mode all` only to permit consultations across projects. Avoid duplicate registrations.

### Initialize a Codex thread

Review the six AMP entries in `/hooks` after installation or upgrade and restart Codex to reload cached commands. SessionStart and UserPromptSubmit supply guidance. SubagentStart links a worker to its parent. Each worker, including Luna, must load $amp, declare its own task and execute with AMP under the parent grant. Never borrow the parent's plan as initialization.

Use the exact command supplied by the hook in a standalone shell call. Replace the task slug, goal and acceptance checks with the current assignment. For example, from the repository root

~~~text
python -I -B "skills/amp/scripts/thread_guard.py" plan --task retry-fix --goal 'Fix retry handling' --checks 'Retry regression passes'
~~~

PreToolUse binds the declaration to the host session and agent before allowing changes. Until then it permits limited reads and initialization. If blocked, retry with the supplied absolute path. For a missing parent link, resume from the initialized parent and verify SubagentStart is active. The declaration records intent only. Continue with AMP workspace notes, decision checks, execution and delivery. It grants no permissions or extra consultations. Scheduled [Watch](references/watch.md) checks stay thread-only. Enforcement depends on trusted hooks and host event coverage.

### Stop follow-up

Stop is registered by default and stays inactive without an explicitly approved private scope. The versioned scope binds a read-only diagnostic to the exact session, turn, delegated input and allowed working directories for at most one hour. A matching unfinished check may request one local read-only comparison. Respect pauses and approvals. Do not create a scope for an unknown future prompt. Registration grants no permission.

### PostToolUse detection

The handler checks for repeated failures, ineffective changes and related regressions after tool results. A successful rerun clears the failed operation. The handler cannot see a final answer written after the last tool call. Before ending a turn, compare the actual outcome with the request. If a local check passed but the result still fails, report what changed, what remains wrong and which check would distinguish the remaining causes. Test any advice before acting on it.

Create .codex/NO_AUTO_AMP in a working directory to opt out of automatic consultation. This does not disable the initialization guard. NO_DISPATCH on its own line in task scratch holds calls. A fresh thread without kickoff gets a private ledger at its first signal. Keep the same task across retries. An active journal, conflicting receipts or missing evidence require manual reconciliation. When a host does not surface hook events, use the manual check below.

At each failed prediction, resume and ten-minute checkpoint, update the same symptom's consecutive ineffective attempts, related symptoms and minutes of active debugging since measurable progress. Reframing the same edit, compiling or changing agents does not reset them. Run the offline check (`scripts/consult.py`) before another edit. Example with two affected regions and a weak result:

```sh
python "<amp-skill-dir>/scripts/consult.py" SCRATCH.md --failures 1 --minutes 8 --symptoms 2 --negligible
```

Supply the full task scratch path. Exit 2 with consult-before-edit blocks speculative edits. Two failed fixes or 15 stalled minutes trigger Sol diagnosis. Consequential recovery unresolved after Sol, or three failures or 20 stalled minutes, triggers Astra when authorized. Negligible improvement or related symptoms also warrant a distinguishing check. Add `--replacement` for multiple new defects after substitution. Exit 0 without a slot means ordinary triage. Errors never authorize an edit.

Honor pauses, user choices, privacy, confirmed facts, budget and prior receipts first. Follow the [decision checkpoints](references/checkpoints.md) before the next fix. For an unresolved trigger **consult before the next fix**. Ask whether to abandon the approach, what shared stage could explain the symptoms, and which reversible comparison distinguishes causes. Challenge the architecture for replacement failures. Combine simultaneous triggers. A known decisive check may run immediately. If inconclusive, consult before tuning. If unavailable, record why, preserve the open question and perform independent checks. Do not ask again without a different decision or materially changed evidence.

Use a v1 ask packet with target, last passing control, one change, prediction versus observation, competing causes and unknowns. Request predictions, a falsifier and an inconclusive result. For visual problems compare matched frames, camera, scale, solver inputs and measured landmarks. Attach only approved, relevant evidence in control/test order using repeated `--attach`. State missing evidence. For example, weak finger relaxation plus wrist distortion warrants a shared deformation test. Another cap tweak would not distinguish causes. A clean bind pose alone cannot verify a driven pose.

After reconciling authorization and the applicable allowance below, pipe the approved JSON to the same check with `--authorized-slot 1` for ordinary slot 01 (substitute the actual available slot). Include `--journal PATH` for an active journal. Use this route for diagnostic asks. It resolves the model, validates locally and passes the identical bytes, profile, ordered attachments and complete fingerprint directly into one run. Never retype a digest. Other operations and reserved reviews retain their own flow below. This helper cannot infer permission or remaining allowance from files alone.

- **inspect-and-revalidate** requires a matching rejection receipt, zero dispatch, no served model and absent marker. Inspect packet, profile, attachments and fingerprint. Reconcile journal and prior intent. Only after correcting the discrepancy and confirming no dispatch, explicitly rerun validation through the helper with the same slot. Never retry automatically.
- **spent** includes interrupted dispatch. Record it and continue independent work. **unknown**, missing output, conflicting evidence or an unmatched marker blocks further calls pending reconciliation. Never replace an intent marker.
- **advice-pending-verification** requires a matching private receipt and one completed live answer from the selected model. Inspect relevance. Record each proposed test, run the smallest authorized one, restore the control and mark verified, contradicted with evidence or pending. Do not equate a receipt with a fix.

In scratch record decision, trigger, receipt ID, dispatch count, usable response, action changed, observed outcome, corrections, time to acceptance, tokens and confirmed cost. At handoff total distinct receipts, usable answers per dispatch, accepted changes and unresolved checks. Include failed calls. Compare with matched local work when available. Keep unknowns unknown and label estimated savings. No raw conversations or secrets.


## One invocation, one answer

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

## Follow Astra's creative judgment

Require Astra for each material choice. Deliver only the selected wording after required checks. Block uncertainty and require a trusted host to enforce the release path.

For delegated creative work under the user's standing Astra-first mandate, Luna must obtain a fresh Astra decision for every material delegated creative choice before delivery. This takes precedence over local shortcuts. Freeze the brief, alternatives, constraints and initial choice. Never substitute a principle card, previous answer or personal judgment. Block every unresolved concern, missing decision or hold. Never reroll.

Only when explicitly authorized, plan N distinct primary decisions and 30–50% extra grouped reviews capped at floor(N/2). Count consumed markers across resumes against the original budget. This scoped exception supersedes the ordinary consultation budget for these authorized calls. Each packet still requires authorized inputs, validation and its own one-use marker. For N=1 use the primary call and hold any residual doubt.

Use `python "<amp-skill-dir>/scripts/astra_release.py" prepare plan.json TASK` from the project root. Reuse the original workspace task slug. Example plan is `[{"brief":"Direct users to verify","texts":["Open email","Check your inbox for the verification link"],"constraints":["Under ten words"],"initial":"0","kind":"text"}]`. Use zero-based string indices. For visual, audio or interaction set kind accordingly and supply candidate descriptions. This replaces the old two-argument command. Historical v1 records and standalone taste_gate.py checks are diagnostic only.

The private astra-release directory beside SCRATCH.md stores one original selection plus JSON rationale, requirements, prohibitions, acceptance and uncertainty per decision. Copy every numbered check ID and status into SCRATCH.md. Keep original sources in the private proof files. Progress from PENDING to IMPLEMENTED to VERIFIED, or BLOCKED with the missing check. On resume compare the original request, response and proof before continuing. MEMORY.md may retain verified principles, applicable conditions, counterexamples and verification methods only. Never substitute memory for a current decision.

For each index i inspect i.artifact (exact text is generated, otherwise save the actual render there). In i.proof.json set artifact_sha256 to its SHA-256. Preserve every source string. Each check needs implementation location, observed result, independent reviewer, relative evidence file path and sha256. For prohibitions document absence. Require actual render inspection and relevant measurements. Only mark VERIFIED after independent confirmation. Missing proof, uncertainty or a changed brief blocks release. Submit only authorized observations for review.

Run the same command with finish then verify in place of prepare. Require both exits zero. Use the exact released.json strings for text and the verified i.artifact bytes for other media. Verify again immediately before delivery. Never deliver stale files after a nonzero exit. Use one locked task directory across handoffs. Group review uses floor(N/2) calls covering pairs or triples. Do not rerun a hold or reset a task. A trusted host must control task identity, review evidence, files and delivery. Local hashes alone cannot authenticate reviewers or prevent bypass.

When a user delegates a creative choice and Astra returns one determinate option, record Luna's initial option before consultation and use Astra's option for the delivered result. Luna's own preference, confidence or “better taste” is not a valid reason to change Astra's choice or blend in a compromise.

Save the exact structured JSON response from Astra's `amp run` beside the decision record. Record its relative path and SHA-256 in `astra_evidence`, alongside the option IDs, user goal, audience, hard constraints, Astra's choice and criteria, Luna's initial choice, final choice, and any override reason with evidence. Bind the candidate artifact to its relative path, final option ID, and SHA-256. Then run `python "<amp-skill-dir>/scripts/taste_gate.py" decision.json`. The gate requires a completed `decide` response with one non-synthetic dispatch, an Astra-served model, and the same selected option; it verifies response and artifact bytes and their declared choices. Exit 0 is required to call the record complete. A mismatch without a documented, approved exception fails. Missing or malformed evidence, unreviewed exceptions, and unresolved policy return nonzero and leave the outcome open.

Permitted override reasons are an explicit user instruction, factual contradiction, safety/accessibility conflict, or infeasible option. Cite the source or observation and obtain independent approval before closing the decision. Audience preference is reported separately and does not override Astra's choice under the user's standing Astra-first mandate. If a later explicit user instruction changes that policy or directs a different choice, record that instruction as the override. Do not silently substitute Luna's preference or claim Astra's choice was followed after an override.

The structured response is an auditable link to Astra's result, not a cryptographic signature: a caller who controls both files can fabricate or replace the response and recompute its hash. The host workflow must capture the response directly from its trusted `amp` invocation, require the check, and independently inspect the option-to-artifact match before accepting the creative artifact. The gate still cannot prove that pixels or wording truly implement the declared option or that Luna's internal preference changed.

Luna drafts the plan and writes the smallest test that could disprove it. Before changing behavior, compare the requested change with what callers rely on today. If a reference contradicts the request, isolate the smallest example and resolve which requirement governs. Astra cannot decide missing user intent.

Pick one question at the point where the answer would change the work. These are alternatives within the same allowance.

- **Intent** — “Given [confirmed goal and constraints], which obligation could this approach miss? What observation would expose it?”
- **Creative direction** — “What different approach would better serve [audience] within [constraints]? How could we compare the results?”
- **Final delivery** — “What would disappoint the user despite [passing checks]? Identify the most valuable remaining action or explain why stopping is justified.”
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

## Deliver

Read the request once more without the workflow instructions. Identify the actual subject and each deliverable. Reconcile updates in order, removing completed or superseded items from open work. Check each proposed answer against every supplied constraint, including the purpose behind it. Do not introduce the tools or names in this guide as subjects of the user's request.

Before sending, look for the most consequential omission in the draft. For a recommendation, explain the tradeoff and how to check the result in use. For a design, trace one concrete example through the proposed workflow, including what happens if it fails. For an evaluation, state what was observed, what remains uncertain and which result would change the conclusion. Include only what serves the request.

Apply explicit scope first. For “only”, “just”, or “stop after” requests, finish the named result and stop there. If the user asks only for the number of layouts, count them and end the turn. Do not apply the keep-going question to expand that boundary. A progress question during ongoing work leaves prior commitments active unless the user limits or pauses that work.

Before ending substantive work, reread the original goal and subsequent corrections alongside the actual result. Can the intended user use it now? Check for dropped commitments, missing evidence and an obvious weakness that would impair the result. A status update or plan suffices only when that is the requested deliverable.

**Before ending a turn, execute the next authorized step.** Compare the latest result with the full user objective. If an unmet criterion has a known, permitted next action, take it in this turn, verify the result and repeat. This applies after a passing test, delivery, failed prediction, plan or worker report. Share milestones as progress updates. Never end with a recommendation, an offer to proceed or a request for permission already granted. Do not wait for AMP Watch, another heartbeat or a user reply.

If a worker owns the action, dispatch it now and follow the result. If a job is running, check its state and follow it through completion when possible. If the route is unclear, run the smallest authorized diagnostic or use bounded recovery. A blocked action leaves independent work open. Honor explicit stops, pauses, plan-only scope and required approvals. Stop when the requested outcome is verified or no useful authorized action remains. In the latter case, state the exact dependency and what would let work resume.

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
