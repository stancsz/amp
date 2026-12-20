# North Star · Make Astra’s engineering methods usable by Luna

**Where should amp enter Luna’s workflow so Luna approaches real engineering problems as effectively as Astra?**

Give Luna and Astra the same repository revision, task, tools and acceptance criteria.
Record how each breaks down the work, chooses a method, implements it, selects
checks and recovers from failure. Compare observable actions, patches and
independently verified behavior. A model’s description of a method cannot
establish that it used that method.

## When to use amp

Luna starts with the requested outcome, a baseline and a focused test. Use
the [amp skill](../skills/amp/SKILL.md) once if a consequential choice remains
after local checks. Select the earliest decision that could invalidate the
most important work. Skip consultation when a known check settles it.

| Decision | Evidence to give Astra | What Luna does with the answer |
|---|---|---|
| Two approaches pass but may differ for a caller | Intended change, current behavior, constraints, competing methods and what the tests observe | Ask which behavior could change silently. Check it separately on both versions. |
| A failure has competing explanations | Smallest failure, last pass, attempted change and predicted causes | Ask for one distinguishing experiment. Run it before changing methods. |
| Green results leave a material claim open | Exact scope, version, results, missing proof and contrary evidence | Ask for a counterexample. Verify it on the final artifact. Hold any candidate with a required failure. |

These are alternative uses of one consultation. The [engineering example](../skills/amp/references/engineering.md)
shows the packet. Luna owns test design, implementation and final verification.
The study measured test compatibility on unchanged patches. Using those tests
to guide repairs is the next experiment.

### Will Luna actually consult?

In the [available Rust benchmark summary](BENCHMARK.md), zero of 12
skill-equipped sessions requested advice. The 64-assignment experiment
assigned decision owners externally. Neither result establishes reliable
self-selection. The revised skill requires a decision before commitment,
when changing recovery strategy and before accepting disputed evidence.
Carry the decision and remaining allowance through handoff.

For a fresh trial, label cases before running them. Pair unresolved choices
with similar tasks settled by a local check. Include pause, missing permission,
spent allowance and resume controls. Give Luna access to the normal CLI
without directing it to call. Record the first consequential edit, validation,
actual dispatch, usable answer and independently verified follow-through
separately. Count timely consultations per eligible task, missed or late calls,
unnecessary calls per settled task and duplicate or unauthorized calls.
Check final correctness in both groups. A synthetic receipt tests routing
only. The skill cannot force an agent to invoke a tool.

## Research design

Introduce one focused Astra intervention at a time. Try a decomposition before
planning, method advice before implementation, a challenge before verification,
and a diagnosis after failure. Require Luna to carry out the work. Keep the
advisor from supplying the patch. Preserve the unassisted baseline and give
direct Astra the same chance to recover.

Also test full decision substitution. Let Astra own the decomposition,
method, acceptance examples, recovery decision and release judgment while
Luna implements. Then return one decision at a time to Luna to determine
where Astra adds value. Keep mechanical acceptance independent of both models.
Start with the [Rust verifier comparison](research/2026-12-20-workflow/FINDINGS.md).
The [64 assignments on eight upstream fixes](research/2026-12-20-ownership64/FINDINGS.md)
show where returning a decision to Luna helped and where apparent gains
depended on the acceptance criteria.

Judge progress by which obligations the implementation satisfies, what defects
the caller discovers, what the repair fixes and what it breaks. Record cases
where Luna already succeeds or advice causes harm. Test the proposed insertion
on fresh tasks and on lookalikes where it should be skipped. Keep interventions
experimental until improvements repeat without losing required outcomes.

“Luna + amp = mini Astra” is a hypothesis. Matching a final score on one task
cannot establish equivalent methods or general ability. The goal is reliable
problem solving and delivery.
