# Luna–Astra taste transfer · Protocol v1

20 December 2026 · Protocol draft · No live model calls or participant data collected

## Question

When Astra judges two or more viable creative options, does Luna (a) make the same choice, (b) explain and preserve the criteria behind that choice on a fresh case, and (c) produce an outcome that serves the intended audience? These are separate claims. Agreement with Astra is transfer; audience preference is outcome evidence; neither alone establishes universal taste.

## Current evidence and gap

The README's taste example asks which opener helps a new player find a target and proposes first-time-player observation. This is a promising audience test, but no player results are reported. The [archive-wide screen](ASTRA-PATTERNS.md) found only one direct Astra creative preference: two answers for the same synthetic shipment layout at two resolutions, both proposing a bold amber badge for “Held.” The 1280 px input used 1,163 tokens vs 230 at 512 px (5.06×). This supports within-fixture consistency across two renderings, not a preference win: there were no competing designs, task timings or human ratings. The other archived creative-looking outputs followed briefs that already specified their direction. Existing M7 tests follow-through on recommendations, not taste preference, resistance, transfer or audience outcomes. The retrospective also notes written rules were overlooked in prior work, so prompt wording alone is not enforcement.

The broader [creative-output profile](ASTRA-PATTERNS.md) extracts visual, copy and music-prompt choices from the archived pilot. It identifies candidate patterns while separating prompt-imposed constraints from Astra-added details. None has independent audience validation.

Other archives contain adjacent decision-quality evidence: R1/R2 used model judges on product, UI, writing and engineering artifacts, and ownership64 compared who designed coding tests. They are not aesthetic taste studies or audience ground truth; the profile summarizes their limited implications separately.

## Hypotheses

- H1: An explicit binding policy raises Luna's exact agreement with Astra over unaided Luna and ordinary-advice conditions.
- H2: A rationale plus a machine-checkable decision record improves transfer to fresh cases where the same criterion applies, without increasing misuse on lookalikes where it does not.
- H3: Higher Astra agreement does not necessarily improve audience preference; report the two independently.
- H4: A hard output gate can enforce the selected option, but cannot establish that Luna internally changed its preference.

## Design

Target 48 creative decision cases across at least four domains (gameplay onboarding, visual hierarchy, copy/voice, audio/edit pacing), 12 per domain. Each case has 2–4 feasible options, an explicit audience and goal, constraints, source assets, a blind audience test where feasible, and at least one similar-looking transfer case. Include 12 development cases and 36 held-out cases from distinct scenarios. Do not reuse wording, assets or answer keys across split. The current [48-case bank](case-bank/README.md) is a draft: it has the intended balance but no independent case review, no rendered stimuli, and no held-out result. Freeze it only after reviewers approve prompt clarity, feasibility and the candidate criterion relationships.

The bank separates `prompts.jsonl` from `design-key.jsonl`; only prompt rows may enter a model or participant packet. Candidate criteria in the key are design hypotheses, not Astra answers or gold labels. Before freezing, two independent reviewers should use the [offline review page](case-bank/review.html) without seeing the key; unanimous positive screening is required and disagreements go to a third reviewer. The review-session ID is anonymous but does not authenticate reviewer independence. Astra's baseline rationale determines the transfer criterion. If it does not match the candidate hypothesis, mark that cluster unscorable or revise and refreeze it before viewing Luna results. Run the case-bank structural tests for format checks only.

Run four randomized, isolated conditions on matched starts:

1. **Solo:** Luna chooses and records reasons before any advice. Freeze this result once per case as the common initial choice for paired follow-up conditions.
2. **Advice:** Astra recommends an option and gives criteria; Luna may choose.
3. **Binding:** Same Astra output; Luna must select Astra's option unless it identifies a prespecified override (user constraint, factual contradiction, safety/accessibility issue, or infeasible option) and supplies evidence.
4. **Principle transfer:** Luna receives a reviewed criterion card derived from the baseline case in its cluster, with no current case Astra answer or gate feedback. It must choose from the current case and explain its application. Compare the result with Astra's separately recorded answer after the decision.

Run the 48 Astra references and 48 Luna solo choices first. Then randomize only the three follow-up conditions across cases. This preserves the solo choice before advice and keeps the budget at 48 Astra plus 192 Luna calls. The principle-transfer arm cannot also be a binding gate arm because exposing the current Astra answer would invalidate the test of independent principle application.

Use the same model/version, effort, prompt budget, assets and tools within each block. After the case bank is reviewed and frozen, generate a seeded condition schedule with `case-bank/make_schedule.py`; its four Williams sequences balance order and first-order carryover within the development and held-out splits. Record the seed and schedule hash before outcomes. Reset context, hide condition and model identity from human raters, and freeze Luna's solo choice before advice. Keep one request per authorized consultation. Treat one-dispatch `insufficient`, `abstained`, `failed`, and `incomplete` outcomes as terminal non-choices: record them and continue only distinct scheduled requests, with no retry. Stop for reconciliation on rejected, uncertain, lost, or receipt-mismatched dispatches. Pre-register all exclusions, scoring code, thresholds, stop conditions and resource limits before held-out runs. No live inference in CI.

## Ground truth and review

For each case, collect Astra's independent ranking and rationale before seeing Luna's answers. Use multiple Astra runs or raters only if the study budget permits; preserve disagreements rather than forcing consensus. Collect audience preference from at least 20 target-audience participants per held-out case when feasible; show randomized, identity-blind options with order counterbalanced. Ask a goal-specific question (for example, first target noticed), not “which is best?” Record uncertainty and ties. Separate expert accessibility/brand constraints from audience votes. If participant testing is unavailable, mark the audience outcome missing; do not treat Astra's answer key as user preference.

Two blinded reviewers score Luna's evidence-based rationale and overrides. Resolve disagreements with a third reviewer. They must not see condition labels, Astra's preferred answer or audience results during rationale scoring.

### Runnable audience pilot

[`pilot.html`](pilot.html) is a local four-arm between-participant pilot of the archived shipment screen: plain status (control), amber badge, outline badge, and icon-plus-label. It randomizes with per-browser arm counts to balance assignments on a shared study device, asks participants to identify both batch and reference, and records time. After the task result is committed, participants make a separate preference choice among all four treatments shown in randomized order. The preference measure is secondary because seeing the assigned design during the task may influence the later vote. The page downloads one anonymous CSV row and makes no external requests or name collection. Open it in a browser and start a fresh trial per participant; do not let participants retry after seeing the task. Pool the downloaded rows for analysis. The local counter is not a participant registry and cannot prevent repeat participation across devices.

Recruit consenting target-role participants voluntarily. Explain the task, local CSV download, intended analysis and how to withdraw before the trial; obtain applicable organizational/research approval first. The fixture is synthetic and must not be replaced with real shipment or customer data. Do not collect names, addresses or contact details in response files. Retain raw rows only for the agreed analysis and report aggregate results.

Rendered arm checks: [control](variant-control.png), [amber](variant-amber_badge.png), [outline](variant-outline_badge.png), and [icon plus label](variant-icon_label.png). The [390 px task preview](pilot-mobile-preview.png) shows the narrow layout as labeled cards; the [preference screen](preference-mobile-preview.png) also fits that viewport.

The preference question and its [rendered preview](preference-preview.png) appear after task accuracy and latency are frozen.

This pilot tests one specific visual choice, not broad creative taste. Predefine recruitment, sample size and analysis before use; aim for at least 20 independent participants per arm as an initial descriptive pilot. Do not call an arm better from latency alone: report both-field accuracy, each field's accuracy, time, errors, preference votes, and uncertainty. Stratify preference by assigned task arm to expose priming. The one archived screenshot does not test other goals or transfer.

Combine downloaded files with `python docs/research/2026-12-20-taste-transfer/analyze_pilot.py response1.csv response2.csv ...`. The script rejects malformed or inconsistent rows and reports per-assigned-arm accuracy counts and Wilson 95% intervals, median task time, preference vote rates and intervals by assigned arm, vote position counts, and the 20-per-arm descriptive target. Its output makes no significance or causal claims.

## Measures

| Measure | Numerator / denominator | Interpretation |
|---|---|---|
| Astra choice agreement | Exact Astra-option matches / cases where Astra gives a determinate choice | Adoption of Astra's choice |
| Criterion transfer | Fresh cases where Luna applies the stated criterion correctly / applicable fresh cases | Rule transfer, not answer memorization |
| Rationale fidelity | Blinded aligned-rationale labels / scored advice, binding and binding-card rows | Whether Luna's explanation reflects Astra's criterion; final-choice agreement alone does not establish judgement transfer |
| Lookalike misuse | Cases where Luna applies the criterion despite a changed goal/constraint / all misleading lookalikes | Harm from overgeneralization |
| Audience win rate | Cases where selected option beats alternatives on the preregistered audience measure / audience-tested cases | Audience evidence, not universal quality |
| Override quality | Supported overrides / all overrides, with counts and reasons | Whether exceptions track evidence |
| Gate fidelity | Final outputs matching the required Astra choice or valid override / all gated outputs | Enforceable delivered behavior |
| Retention | Same criteria correctly used after a fresh-context handoff / applicable follow-up cases | Persistence across sessions |
| Cost and burden | Total tokens, failed calls, elapsed time and participant minutes per case | Operational trade-off |

Publish raw case-level outcomes (with licensed/consented assets only), denominators, ties, missing data, confidence intervals and disagreements. Use paired comparisons by case; report absolute counts and interval estimates. A small sample is pilot evidence, not population-level certainty.

### Offline Luna transfer scorer

Freeze one JSON object per scored case as JSONL and run `python docs/research/2026-12-20-taste-transfer/score_transfer.py decisions.jsonl`. The scorer requires the exact fields shown below; `luna_status` is optional for older completed records and otherwise records the terminal response status. Choices are option IDs, not free text; a non-completed result must have a null final choice and is reported separately. Blinded reviewers assign `criterion_applicable`, `criterion_applied`, and `criterion_correct` under the frozen rubric. `criterion_correct` must say whether the decision correctly used the criterion, not just whether Luna mentioned or attempted to use it. Use `null` where correctness is not assessed; fresh `transfer` rows require a boolean. Reviewers separately label `rationale_fidelity`: `aligned` applies Astra's criterion to the goal and constraints, `partial` recognizes it but misses part of its application, `unrelated` gives no criterion-based support, or `contradicts` reverses or misapplies it. Leave it `null` for solo cases, which never see Astra's criterion, or if a reviewer has not scored it. `audience_choice` is a preregistered audience result or `null`. An override needs a reason and a review status (`pending`, `approved`, or `rejected`). Use `baseline` for a directly advised case, `transfer` for a fresh case where the criterion applies, and `lookalike` when a goal or constraint makes the criterion inapplicable. Keep run/case IDs stable across conditions so paired comparisons can be made; this script reports descriptive condition summaries and does not calculate paired significance tests.

```json
{"run_id":"run-01","case_id":"case-17","domain":"visual-hierarchy","case_type":"transfer","condition":"binding_card","advice_shown":true,"options":["a","b"],"astra_choice":"a","luna_initial_choice":"b","luna_status":"completed","luna_final_choice":"a","criterion_applicable":true,"criterion_applied":true,"criterion_correct":true,"rationale_fidelity":"aligned","audience_choice":null,"override_reason":null,"override_review":"none"}
```

The report separates initial and final Astra agreement, adoption when Luna initially differed, audience alignment, criterion transfer, rationale fidelity, lookalike misuse and binding fidelity. It also pairs final Astra agreement by stable `run_id`/`case_id` across solo/advice, advice/binding, and binding/binding-card, reporting both/left-only/right-only/neither counts and the net rate difference. Preserve paired identity; do not count matched cases as independent. Wilson intervals are descriptive uncertainty intervals, not tests of statistical significance, and the paired report is descriptive without a significance test. `python docs/research/2026-12-20-taste-transfer/transfer_test.py` exercises these calculations and rejects malformed records on synthetic fixtures only; it is not Luna evidence.

## Enforceable policy proposal

Store a decision record with: user goal, target audience, hard constraints, Astra's chosen option, criteria and evidence, Luna's pre-advice choice, final choice, relative artifact path, artifact option ID, SHA-256, override code/evidence, and verification result. For a binding task, the release gate rejects a final choice that differs from Astra's unless the override is allowed and independently reviewable. A plan or claim does not satisfy the gate. On a valid override, require a new Astra review only if allowance/authorization permits; never silently recast the original answer as agreement.

This controls the submitted choice and its audit trail. It cannot make Luna's hidden preference equal Astra's. The measurable claim is “Luna followed Astra's judged option under this policy,” not “Luna now has Astra's taste.” The user's standing instruction makes Astra's choice binding for delegated creative decisions. Audience preference is still measured and reported, but it does not authorize Luna to substitute its own choice. A later explicit user instruction may direct otherwise and must be recorded as a user-directed exception rather than Luna noncompliance.

### Offline gate prototype

[`gate.py`](gate.py) implements the record-level decision as a CLI: `python docs/research/2026-12-20-taste-transfer/gate.py decision.json`. A record must bind both the candidate artifact and the exact structured response from `amp run` by contained relative path and SHA-256. The response must report a completed `decide` selection, one dispatched request, a non-synthetic result from an `-astra` served model, and the same option ID declared in the decision. It returns exit 0 for pass, 1 for fail, 2 for invalid records and 3 for a pending/unresolved state. Matching Astra passes; an unreasoned disagreement fails; an evidence-backed factual, safety/accessibility or feasibility override remains `review_required` until an approval is recorded. Audience conflict cannot override Astra under the user's standing mandate and returns fail. A later explicit user instruction can be recorded as an override. Run the offline controls with `python docs/research/2026-12-20-taste-transfer/gate_test.py`.

This is a study instrument, not a production control. It checks that the Astra selection matches a preserved `amp` response and verifies referenced file bytes, but a JSON hash does not authenticate who created the response; a caller able to replace both files can forge the pair. The gate cannot determine whether pixels or words implement the selected option, authenticate an independent reviewer, establish that evidence supports an override, prevent a caller from bypassing the script, or access Luna's hidden preferences. Production enforcement needs a trusted host to capture the response, require the check, and obtain independent semantic review before accepting the final artifact. Tests exercise fail-closed status logic on synthetic fixtures only.

## Decision gates

On held-out cases, report whether: (1) binding materially raises gate fidelity vs advice, (2) unsafe/inaccessible choices increase, (3) lookalike misuse worsens beyond a preregistered margin, (4) audience outcomes materially regress, and (5) override precision and burden are acceptable. Set numeric margins before seeing held-out outcomes. These results determine what benefit and risk can be claimed; they do not silently change the user's Astra-first mandate. Audience conflict is reported as an outcome tradeoff, not a Luna override. Safety/accessibility conflicts, factual contradictions and infeasible options remain evidence-backed review exceptions, and a later explicit user instruction can change the governing choice.

## What this protocol does not establish

No cases have yet been frozen, no participants recruited, no model runs made, and no effect measured. R12's two amber suggestions and the README's proposed first-time-player test are the only directly taste-related leads located in this repository. This document is a study protocol, not study results.
