# AMP implementation plan

Local implementation · [QA evidence and outstanding release checks](research/2026-12-31-amp-qa/README.md)

Follow the [North Star](NORTH_STAR.md). This is the single active checklist. Complete steps 1–6 in order and verify each before moving on. The [archive](archive/) preserves earlier proposals.

**Before step 1**, freeze the [12-item baseline](archive/2026-12-31-luna-performance.md), [30 independent checks](archive/2026-12-31-luna-delivery/recheck/README.md), task selection rules, starting revisions, inputs, prompts, tools and blind grading criteria. Set identical per-task cost and time limits across runs, including every model and retry. Reserve unseen tasks for comparison and fresh cases for confirmation.

[Dory on ARC](research/2026-12-31-arc-dory-4b/README.md) solved 0/5 with and without AMP. Errors or rejections rose from 28 to 50. No stronger advisor supplied solutions. [Schema replay](research/2026-12-31-arc-dory-schema/README.md) improved valid requests from 7/12 to 12/12 without running tools. Test whether simpler actions lead to more verified solutions on Luna.

## Reliable execution

- [ ] **1. Fix stale-turn detection** · Luna 03

  Match the session, actor and turn. Warn once per confirmed completion, abort or supersession. The executor checks current instructions and prior effects before continuing and drops superseded actions. Unknown or delayed identity gets minimal local diagnostics only. Never transfer authority or overwrite a plan on uncertainty. Hooks stay advisory even when logging fails.

  **Verify** with delayed events, parallel tasks, compaction, resume, aborted turns and completed successors. Check zero false or duplicate warnings and zero stale writes in execution replay. Check fresh and upgraded installations.

- [ ] **2. Record execution once** · Luna 10

  Reuse the task journal for stable task, turn, step and attempt IDs, operations, versions, outcomes, evidence, consultation usage and remaining allowance. Recover authorization from the original grant. Keep unknown state explicit and sensitive data out of logs.

  **Verify** duplicate delivery, concurrent writes, renamed steps and interrupted resumes preserve failures and limits without double counting or replaying a request.

  **Installation parity.** At build and upgrade time, compare the shipped guide and helper hashes with the intended release. Replay the same pending and cleared checkpoint cases through checkout, fresh install and upgrade, especially `delivery_gate.py`. Record the loaded versions once. Reject mismatches before a run starts. If discovered later, retain and report the attempt as invalid and mark the pair inconclusive. Add no per-action scan or hook block.

- [ ] **3. Generate verification evidence** · Luna 04

  Record each exit code, expected reproduction, input and output summary, allowed scope and test result against the final version. Luna checks objective criteria independently of AMP’s completion flag. Escalate ambiguous or disputed acceptance to Astra.

  **Independent acceptance.** Before editing, derive expected outputs, allowed differences and unaffected controls from untouched inputs. Run deterministic checks against the resulting artifact. Hashes identify the version. Luna’s labels and a completion flag cannot prove correctness.

  **Verify** a stage override leaves the global default and other consumers unchanged. Reject the known global edit, a masked failure and any result changed after testing. Require a fresh check on the corrected version. Reconstruct a valid result from the journal.

## Reliable Astra decisions

- [ ] **4. Unify advisor routing** · Auth 1–6

  First reproduce the existing defaults offline. Use one resolver for both tiers, previews, validation, review, dispatch and release helpers, including model-only calls. Honor explicit CLI and tier selections. Otherwise use the fixed OpenAI API when the process has a locally valid `OPENAI_API_KEY`. Only an absent variable selects Codex automatically. Empty, malformed or unreadable values fail locally. Require authorization for the chosen billing source before sending. Keep offline commands offline.

  Fill trusted IDs and capture the revision before review. Bind the review to that revision, provider, endpoint, model, effort and billing source. Reject an unsent review if the revision or route changes. Never refresh its binding silently. Completed decisions retain their original verified receipts. Validate the served model, provider and single dispatch in every caller, including the checkpoint policy. Remove AMP-owned default pins, preserve user overrides and show their source. Ship both providers in the standard live build and update help, setup and installed copies.

  **Verify** the [routing matrix](archive/2026-12-31-auth-routing.md) with isolated homes and fake transports for both tiers. Include explicit overrides, missing permissions, changed keys, unsupported builds, custom endpoints, timeouts and 429s. Expect zero or one send, no probes, credential leakage or fallback. On disagreement stop rollout and restore binary and helper together.

- [ ] **5. Enforce Astra decisions at the host** · Astra gate

  Check every controlled execution path before dispatch, including each action in a batch. Allow only host-confirmed routine work or work covered by a verified Astra decision. Otherwise obtain authorized Astra guidance first. At the first nonroutine step capture dependencies, scope and acceptance criteria. Recheck on changed scope, material evidence or instructions. A stop or missing authorization takes precedence.

  Track failures by stable step across turns, renames and restarts. Allow safe read-only diagnosis. Never repeat an unchanged failure.

  - **Invalid input** — Reject before dispatch. Allow one targeted correction. If still invalid, stop that action for diagnosis. Validation errors neither count as execution failures nor reset them.
  - **Execution failure** — Exclude expected reproductions. After one unexpected failure, allow one routine correction within scope and require a passing retest. Two consecutive failures require Astra before another fix. Any consequential recovery or existing escalation trigger requires Astra immediately, even within an approved plan.
  - **Advisor failure** — Pause the affected decision immediately. Continue independent work without retrying the advisor automatically.

  **Verify** omission, false routine labels, split actions, renamed retries, restarts, invalid receipts, unavailable Astra and exhausted allowance. Covered work and ordinary reads cause no duplicate calls. Document uncontrolled paths and text-only decisions as outside the guarantee.

  **Intervention quality.** Astra sets the decision and constraints. [Luna designs and runs](research/2026-12-20-ownership64/FINDINGS.md) the smallest check that distinguishes the fix from the original defect. For regressions, show the expected baseline failure, corrected pass and unaffected control. Review recorded decisions offline for timely, late, missed, unnecessary or reused advice. Trace each to the action and verified result. Count a call as useful only with evidence of its contribution.

## Prove amplification

- [ ] **6. Simplify routine work and measure outcomes**

  | Item | Change and smallest useful check |
  |---|---|
  | Luna 01 · Startup | Declare once, then combine independent reads and baseline checks. Observe results before recording the start. Resume without repeating prior effects. Measure time to first useful action. |
  | Luna 02 · Guide | [Keep the shared AMP default to one instruction](#luna-02-minimal-amp-default). Put behavior in the skill and load detailed procedures on demand. |
  | Luna 05 · Risk | Reduce bookkeeping only for host-confirmed routine reads or reversible, objectively verifiable work. Test all four levels, including a single global setting that must escalate. Retain evidence and required checks as scope grows. |
  | Luna 06 · Actions | Show only the chosen operation’s parameters. Use deterministic code to validate fields, path, authority and the step 4 binding where required. Return a precise correction for that action only. Batch independent checks with separate statuses and preserve ordering and stop rules. Replay malformed inputs, then count accepted, executed and verified actions separately. |
  | Luna 07 · Recovery | Apply step 5. Correct only the invalid field, fetch missing context or isolate the failed check. Replay all three failure types across turns. Verify a rejected request cannot clear an execution failure. |
  | Luna 08 · Notes | When notes are required, read both at startup, then load changes by task and version. Reread on gaps or conflicts. Confirm a new stop instruction survives resume and stale lessons stay out. |
  | Luna 09 · Output | Return the result, revision and evidence link. Keep the first error, exit status and truncation notice. Check a hidden intermediate failure remains visible and redacted details are retrievable without routine rereads. |
  | Luna 12 · Measurement | Recompute the three-task baseline offline from the journal. Mark missing data unknown. Apply the comparison below without a resident worker, extra inference or synchronous reporting on normal tasks. |
  | Luna 11 · Evo | Require two independent supporting cases and a held-out counterexample. Load a lesson only where it applies. Check unrelated prompts stay unchanged. Require user review before merging or retiring lessons. |

### Luna 02. Minimal AMP default

Checkout [setup/AGENTS.md](../setup/AGENTS.md) in full

```markdown
# Use AMP
- Use $amp for every task.
```

The current template repeats rules that [SKILL.md](../skills/amp/SKILL.md#before-the-first-consequential-action) already gives for Astra, Sol, recovery and handoffs. The shorter version depends on the host loading the skill. The Dory results above did not test this change.

- [x] Check the skill first. Keep the user's goal, scope, approvals, stop conditions and responsibility for execution and verification explicit. Reuse the existing Astra and Sol rules. Keep project commands and personal preferences in their own files.
- [x] Shorten the shared template and update the sibling `agents-md/tests/test_managed_sync.py` together. Check the exact one-line instruction and intact personal section. Run sync twice in a temporary home and verify that hooks and trust settings stay unchanged.
- [ ] Compare both defaults on the same routine check, consequential breakdown, recovery and resumed task with changed instructions. Verify the skill loads, routine work stays local, Astra guides consequential choices and only the affected decision pauses when Astra is unavailable. Check a user stop is honored. If the host skips the skill, resolve activation before rollout.

### Step 6 acceptance

1. **Replay offline.** Change one factor at a time. Preserve 30/30 checks. Roll back regressions in scope, stale writes, permissions, mandatory decisions or evidence integrity. Save results and failures in a fresh dated research folder.
2. **Compare unseen tasks** covering scoped configuration, irregular data and code regressions. Live runs require separate authorization outside CI. Start clean, alternate order and keep mandatory host controls. Mark unavailable comparisons untested.
   - **A** — Luna Medium alone.
   - **B** — Luna with the same AMP configuration as C, except for Astra guidance, only where permitted.
   - **C** — Luna with AMP and Astra.
   - **D** — Direct Astra as the quality and token reference.
3. **Score every attempt**, including failures and timeouts. Report paired wins, losses, ties, false completions, missed decisions and authorization violations. Track valid, executed and verified actions, repeats, rework, time to first useful action and delivery, total cost and tokens by model. Report invalid attempts separately under step 2 of the implementation plan.
4. **Interpret the comparisons.** C versus A measures overall gain. B versus A measures AMP without Astra. Attribute C versus B to Astra only when guidance is the sole difference. Use D for the [North Star targets](NORTH_STAR.md). The [previous-policy comparison](../tests/astra_guidance.md) answers a separate regression question.
5. **Decide what ships.** Require the North Star safeguards. Claim amplification on the tested set only with additional verified solves and no lost solves at equal budget. Mixed, tied or incomplete results are inconclusive. Keep cheaper or faster paths when quality holds. Remove optional work without demonstrated benefit, including any default second model pass. Confirm gains on fresh tasks.

## Rejected approaches

| Rejected | Reason |
|---|---|
| Blocking from stale-turn hooks or treating silence as approval | Only the host controls execution and grants. |
| Letting Luna self-exempt by file count, reversibility, local tests or a Sol receipt | These cannot establish that Astra covered a consequential choice. |
| Letting Luna change strategy after repeated failure or settle disputed acceptance | Diagnosis and objective checks do not confer decision authority. |
| Treating credentials as spending permission, switching billing after failure or retrying an advisor recursively | Each authorized request has one route and at most one send. |
| Replaying completed advice after a provider change or reusing a stale unsent review | Completed evidence and permission for a future dispatch have different lifetimes. |
| A second journal or a speed target that weakens checks | Keep one evidence history and preserve quality, permissions and coverage. |
