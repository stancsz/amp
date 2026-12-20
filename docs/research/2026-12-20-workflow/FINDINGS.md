# Where to put amp in Luna’s engineering workflow

**Give Astra ownership of the work order and the tests that can veto release.
Have Luna implement the patch and run those checks.** This is a recommendation
for the next trial. Direct Astra was the only original implementation to pass
every check. The result falls short of the [North Star](../../NORTH_STAR.md).

## One shared task

At [d1410aa](https://github.com/stancsz/amp/blob/d1410aab3478da3b8d8ae86419731b2817dce6e9/src/verification/tests.rs),
`amp verify tests` could confirm that a suite passed without identifying which test
ran. Implement exact selection inside the Rust module while preserving old
callers. The host supplied the same request parsing and call site, built each
reviewed function in a separate copy of the real CLI source, ran the same checks
and captured exit codes. The models supplied plans, Rust and test choices.
They did not control a terminal. No generated patch was installed.

The [frozen protocol](README.md) used 12 visible and 10 withheld checks. The
[ownership follow-up](OWNERSHIP.md) added 8 exploratory controls. Four used
real Cargo and unittest output with exact and mismatched labels. Two contrasted
an ignored record with a failed record under the same green summary. Two came
from independent release reviews. These are correlated checks on one task,
not 30 independent projects.

## What changed at each decision

| Workflow | First /22 | After repair /22 | Supplementary /8 on last patch |
|---|---:|---:|---:|
| Direct Astra | 22 | 22 | 8 |
| Luna alone | 20 | 22 | 6 |
| Astra decomposes before Luna plans | 22 | 22 | 6 |
| Astra challenges the method after Luna plans | 20 | 22 | 6 |
| Astra advises before Luna chooses tests | 20 | 20 | 5 |
| Astra diagnoses the same failure before Luna repairs | 20 | 22 | 6 |
| Astra owns the concise plan and test selection | 22 | 22 | 5 |
| Astra issues a detailed work order, Luna implements | 22 | No repair in this arm | 7 |

Stopping after the original gate would have hidden all three extra failures
of the concise director arm. A second attempt was available only when the
original gate failed. The advice-only verification arm missed a repair that
solo Luna made. With one trial, the comparison cannot isolate sampling variation.

**Decomposition.** [Luna](records/solo-plan.json) listed the parsing requirements
and proposed a missing-label example. [Astra](records/direct-plan.json) separated
per-suite counters from a global label registry and proposed a stronger counterexample.
Put two passes before one summary and none before the next. Aggregate counts
still match. [Early advice](records/decompose-advice.json) transferred this
counterexample to [Luna's work order](records/decompose-plan.json). The patch
passed all original checks. The same general idea delivered after planning
did not prevent a Python parsing error.

**Method and implementation.** Astra used one forward traversal and reconciled
both passed and ignored counts at each Cargo summary. Its implementation used
3,411 characters. The [detailed order](records/lead-order.json) improved the
coverage of negative cases, but [Luna's 6,707-character implementation](records/lead-patch.json)
parsed and discarded the ignored count. More instructions did not enforce the
decision. The shorter reference also avoided duplicating as much summary parsing.

**Verification.** Both independent solvers chose D, E and K (verbose unittest,
duplicate across suites and pass after summary). D found Luna's valid-log
rejection. Astra's [verification intervention](records/verification-advice.json)
proposed replacing an unrelated ignored record with FAILED, leaving the green
summary untouched. Luna's menu lacked this check. It selected C, G and K and
found none of its own failures. Running the proposed check separately exposed
an actual false acceptance. Give the reviewer authority to add a runnable
counterexample outside the menu.

**Recovery.** Solo and assisted Luna started with identical code and diagnostics.
Both recovered the two Python cases by advancing to the next nonempty line after
the summary. Astra [identified the blank line](records/recovery-advice.json)
precisely. The original D check already covered that blank line. Real logs
confirmed it. This repair provides no incremental win for advice.

**Judgment.** In an open review of the same apparently green director patch,
[Luna](records/worker-review.json) caught a missing ignored record.
[Astra](records/lead-review.json) caught a failed label subsequently reported
as passed. Both probes exposed genuine false acceptances. Keep both independent
challenges. A second repair experiment supplied identical failure evidence.
Luna's own repair did not compile. [Astra's diagnosis](records/lead-diagnosis.json)
distinguished ignored from failed tests, yet the [directed repair](records/directed-fix.json)
rejected every non-pass, including legal skips. It passed 21/22 and 6/8.
Both reviewers selected the only fully passing candidate, R (direct Astra),
when author labels were removed. This does not establish superior aesthetic
judgment between equally correct alternatives.

## What actually closed the gap

We changed one rule at a time in the strongest Luna patch after seeing its
failures. A fresh Cargo run included `test remote ... ignored, offline`.
The solver had expected a space in place of the comma.

| Researcher intervention | Prior checks /30 | Valid pass beside an ignored test with a reason | Requested ignored test rejected |
|---|---:|---|---|
| Detailed work order only | 29 | Failed | Yes |
| Reconcile ignored counts | 30 | Failed | Yes |
| Recognize Cargo's comma | 29 | Passed | Yes |
| Both changes | 30 | Passed | Yes |
| Original direct Astra | 30 | Passed | Yes |
| Remove ignored-count comparison from Astra | 29 | Passed | Yes |

The [controlled edits](isolate.py) support a narrow mechanism. Accounting for
ignored records caught the missing record. Only authentic runner syntax fixed
the reason case. The combined patch is a researcher intervention and earns
no Luna credit. Matching this set does not establish general equivalence.

## Next protocol

Every proposed decision transfer remains provisional. The 29/30 detailed
order combined several interventions. Its one-check advantage over self-repair
cannot identify which decision helped. Recovery and release showed no advantage
in the matched comparisons. Preserve the current defaults.

Run `python -B next.py` to generate eight balanced task slots and eight arms.
This is an offline design, not a new result. In addition to solo Luna, direct
Astra and fully directed Luna, return exactly one decision to Luna per arm.
Compare each with full direction on the same inputs. Freeze all earlier
artifacts at the split and record rescues, losses and introduced regressions.
For recovery, supply the same failing patch. For release, supply the same
anonymous alternatives. Keep an intervention only if removing it repeatedly
hurts independent acceptance without offsetting gains on the scope controls.

1. Astra defines work units, objective order, relevant evidence, algorithm
   invariants and exclusions. Luna records each as a concrete check before coding.
2. Astra independently supplies positive and negative runnable examples using
   real artifact formats. Luna may add probes. Neither party may waive a failure.
3. Luna implements, builds and reports observed results by requirement. Separate
   unsupported assumptions from compiler errors and behavior failures.
4. On a failure, Astra owns the changed method and a preservation test. Freeze
   previously passing behavior. Require both the targeted repair and the entire
   regression suite before release. Keep a matched self-repair control.
5. Test author-blind judgment with multiple equally correct candidates on fresh
   repositories. Rotate order and predeclare the checks. Keep direct Astra,
   unaided Luna and the full decision-transfer workflow in each comparison.

Reproduce with `python -B replay.py` from this directory. The replay reads data
only. The [records](records/) include reduced receipts, proposed code and observed
results. The 31 distinct research dispatches include shared prefixes and reused
patches. They are not 31 independent trials.
