# North Star · Make Astra’s engineering methods usable by Luna

**Where should amp enter Luna’s workflow so Luna approaches real engineering problems as effectively as Astra?**

Give Luna and Astra the same repository revision, task, tools and acceptance criteria.
Record how each breaks down the work, chooses a method, implements it, selects
checks and recovers from failure. Compare observable actions, patches and
independently verified behavior. A model’s description of a method cannot
establish that it used that method.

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
