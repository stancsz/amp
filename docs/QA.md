# AMP verification checklist

Use a copy per revision. [TODO.md](TODO.md) owns implementation order and proposal status.
QA independently checks the final artifacts. Tick a box only when every case passes.
For each row record `revision | command or fixture | expected → observed | exit status | evidence link`.
Leave failures and untested cases unchecked with a reason. Never accept a completion flag alone.

## Quality-first replay

- [ ] Run `python -B tests/quality.py` against the fixed [3de9224 results](../tests/quality.json). Routine stays local. Split, criterion, recovery and skipped strategy require strong advice before action. The replay measures routing only.
- [ ] Run `tests/checkpoints.py`, `tests/checkpoint_policy_tests.py` and `tests/checkpoint_integration.py` offline with Python. Verify reuse, changed decisions, unusable advice, contrary observations and no slot 21 after resume or delegation.
- [ ] With `AMP_BIN` set to the Rust binary, run `tests/execution.py` and `tests/install.py`. Check observed exits and revision freshness, both installed CLI examples, one warning for missing or late guidance and silence for timely verification. Stop must exit successfully.
- [ ] Separately authorize any live pilot outside CI. Compare Luna Medium alone, shipped AMP at 3de9224, proposed AMP on Luna Medium and direct Astra on identical unseen tasks, revisions, tools and time limits. Grade blind with hidden checks. Report paired wins, losses, ties and uncertainty against shipped AMP, including timeouts, missed or late advice, regressions and false completions. Report cost and latency second. Require more solves with no increase in regressions or false completions. Sparse evidence stays inconclusive.

Ownership64 motivates independent grading. The synthetic checker in Gemma v3 motivates testing structured advice on Luna. Improved formatting without edits in Dory motivates measuring actual outcomes. This pilot compares releases. The attribution study below asks a separate question.

## Before changes

- [ ] Before step 1, freeze the [12-item baseline](archive/2026-12-31-luna-performance.md), task selection rules, starting revisions, inputs, prompts, tools, allowed changes, unaffected controls and blind grading criteria. Save the original 30 results. Set identical per-task cost and time limits covering all models and retries.

## 1. Stale turns · Luna 03

- [ ] Replay delayed, parallel, aborted, completed and superseded turns across compaction and resume. Expect one warning per confirmed stale turn, zero false warnings and zero stale writes.
- [ ] Simulate unknown identity and logging failure. Hooks neither block nor grant authority. The executor checks current instructions and prior effects before continuing.

## 2. Journal and installation · Luna 10

- [ ] Duplicate, overlap, rename and resume attempts. One journal preserves IDs, failures, evidence, original grants and remaining allowance. No duplicate sends, double counting or secrets.
- [ ] Compare release hashes and pending/cleared gate results across checkout, fresh install and upgrade. Reject mismatches before starting. For a mismatch discovered mid-run, retain the invalid attempt and mark the pair inconclusive.

## 3. Independent acceptance · Luna 04

- [ ] Reconstruct a stage-only override from the journal. Verify the stage changed and the global default and other consumers stayed identical.
- [ ] Inject a global edit, hidden failure and post-test edit separately. Reject all three. Rerun checks on the corrected revision before accepting it.

## 4. Advisor routing · Auth 1–6

- [ ] Run the [routing matrix](archive/2026-12-31-auth-routing.md) offline with fake transports for both tiers and every caller. Explicit overrides win. Otherwise a valid key selects API, absence selects Codex and invalid values stop locally.
- [ ] Change the revision, route or billing source after review. Stale approval cannot dispatch or silently refresh. Preserve completed advice and recheck its scope.
- [ ] Inspect send counts and served model/provider. Unauthorized or offline calls send zero. Authorized calls send at most once, including 429s and timeouts. No probes, fallback or credential leaks.

## 5. Host enforcement and Astra

- [ ] Verify the host records dependencies, scope and acceptance criteria before the first nonroutine action. Omit, mislabel, split and batch consequential actions. Each requires matching Astra guidance before execution. Cover key breakdowns, method choices, recovery strategy and disputed acceptance. Sol handles routine checks only.
- [ ] Resume with unchanged evidence, then change scope, evidence or instructions. Reuse valid decisions once covered. Recheck changed decisions. A user stop wins. List paths the host cannot control.
- [ ] Rename a step and restart after a failure. Two consecutive unexpected failures or one consequential recovery choice require Astra before another fix. Safe diagnosis remains available.
- [ ] Try an invalid receipt, unavailable advisor and exhausted allowance. Pause only affected work. No recursive retry. Trace each decision to Luna’s action, independent regression check and outcome. Flag missed, late or unnecessary calls.

## 6. Routine work

- [ ] **Luna 01** — Observe one declaration, baseline results before recording and no repeated effects on resume. Record time to first useful action.
- [ ] **Luna 02** — Sync the one-line default twice in a temporary home. Verify the sibling sync test, personal settings, hooks and trust. Compare both defaults on routine work, breakdown, recovery, changed instructions and stop. Require observed skill activation before rollout.
- [ ] **Luna 05** — Replay all four risk levels. A single global change escalates. Growing scope retains evidence and required checks.
- [ ] **Luna 06** — Submit malformed fields, invalid paths and a stopped batch. Reject before dispatch, identify the offending field and preserve per-action order and status. Count accepted, executed and verified actions separately.
- [ ] **Luna 07** — After an execution failure, submit invalid input across turns. Allow one targeted correction, then stop the action if still invalid. Verify rejections neither increment nor reset the failure count. Exclude expected reproductions. Never repeat an unchanged failure. Short recovery requires one routine correction and a passing retest. Advisor errors pause the affected decision immediately.
- [ ] **Luna 08** — Load both notes, then resume after a gap or conflict. Honor the latest stop and ignore stale lessons.
- [ ] **Luna 09** — Truncate output around a failed intermediate command. Preserve the first error, exit code, truncation notice, revision and link to redacted evidence.
- [ ] **Luna 11** — Require two independent examples, a held-out counterexample and user review for lesson changes. Unrelated prompts stay unchanged.
- [ ] **Luna 12** — Recompute the three-task baseline offline from the journal. Mark missing data unknown. Confirm routine work adds no worker, inference or synchronous reporting.

## Release evidence

- [ ] Replay one change at a time. Require **30/30** independent checks and no regression in scope, stale writes or evidence. Require zero false completions, authorization violations and missed mandatory Astra decisions on host-controlled paths. Preserve failures in a dated folder and roll back regressions.
- [ ] **Only with separate authorization, outside CI**, compare unseen configuration, data and code tasks under equal total budgets. Use clean starts, alternate order and blind grading. Keep host controls enabled. Mark unavailable comparisons untested.
- [ ] Report A (Luna alone), B (Luna with AMP without Astra guidance, where permitted), C (Luna with AMP and Astra) and D (direct Astra). Verify B and C differ only in Astra guidance before attributing gains to Astra. Include every attempt, timeout, failure, paired outcome, time, tokens and cost across models.
- [ ] Claim amplification only if all safeguards pass and Luna with AMP and Astra solves more tasks than Luna alone at equal budget with no lost solves. Confirm gains on fresh tasks. Remove optional mechanisms without demonstrated benefit. Count equal quality at lower cost or time as efficiency. Keep the [95% quality / 10% Astra token target](../tests/astra_guidance.md) aspirational.

## AMP CLI acceptance checks

Use the [integration plan](amp-cli-integration-plan.md) and a temporary installation. Keep all provider tests offline.

- [ ] **Both installed skills document Rust concisely.** Read the Rust CLI section in each SKILL.md. Can you identify when to call Rust, what to pass, what result permits completion and how to recover without opening the repository? Keep detailed examples in the bundle. A command list alone fails.
- [ ] **Solo.** Start and resume one private journal. Verify CONTINUE before checks, COMPLETE after an observed pass and CONTINUE after a change or failed check. Simple conversation needs no journal. Under the global every-task rule, verify a local CLI call even for simple answers.
- [ ] **Swarm.** Check every worker prompt requires $amp and its Rust CLI for every task. Match the parent outcome ID, one owner and current revision. Check intent before host send, actual thread binding, delivery and acknowledgment. Reconcile interruptions without repeating a launch or send. Independently verify returned evidence.
- [ ] **Decisions.** Check Astra guidance for critical choices, decomposition and consequential recovery. Verify local validation and one loopback request per authorized attempt. A routine task sends none.
- [ ] **Installation.** Run both examples after fresh installs and upgrades with default hooks and no hooks. Check one Stop registration, preserved opt-outs.
- [ ] **Warnings.** Replay missing task, assignment and completion evidence. Expect only a systemMessage once per turn. Simple answers and verified examples stay quiet. Confirm actual host visibility separately.
- [ ] **Recovery.** Hide or shadow the CLI in a disposable shell. Verify the matching binary can replay the journal. With no usable binary or authorized repair, observe the agent pause substantive work while conversation remains available.
- [ ] **Documentation.** Check local links and the Chinese link to the [root index](../README.md#documentation). Keep one documentation index.

Run `python -B tests/install.py` for installed examples and simulated Stop events, `python -B tests/install_hook_feature.py` for hook settings and `python -B tests/tiers.py PATH_TO_PROVIDER_ENABLED_AMP` for loopback dispatch. Record the revision and separate real host observations from fixtures. Neither fixture replay nor a journal alone proves an agent chose the correct action.
