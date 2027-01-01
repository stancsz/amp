# AMP verification checklist

Use a copy per revision. [TODO.md](TODO.md) owns implementation order and proposal status.
QA independently checks the final artifacts. Tick a box only when every case passes.
For each row record `revision | command or fixture | expected → observed | exit status | evidence link`.
Leave failures and untested cases unchecked with a reason. Never accept a completion flag alone.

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
