# Dory and AMP on SWE-bench

Determine whether Dory with AMP can solve real repository issues competitively with Luna using the same scaffold and grading. Existing pilots do not establish parity.

## Proposed scope

- Start with a small matched development pilot to verify the runner, actual model identity, hardware and official grading.
- Freeze a disjoint, seeded Verified sample for the comparison after the pilot. Run both arms on identical cases with the same tools, prompts, budgets and timeouts.
- Grade patches with the official SWE-bench harness. Record resolved cases, paired disagreements, dispatch failures, latency, calls and cost. Report all assigned cases and separately the paired valid subset.
- Compare Dory plus AMP with Luna plus AMP. A separate Dory without AMP arm would measure AMP's contribution if separately approved.

## Proposed decision rules

- Predeclare a meaningful noninferiority margin and sample size before confirmation. Report paired uncertainty and call inconclusive results inconclusive.
- Stop on identity mismatch or budget exhaustion. Preserve frozen runs and keep development separate from confirmation.

## Open questions

- Is the immediate goal a bounded feasibility pilot or a powered parity claim?
- What compute and spending cap is authorized for a future run?

## Sources

- [SWE-bench overview](https://www.swebench.com/SWE-bench/)
- [SWE-bench Verified](https://www.swebench.com/verified.html)
- [Evaluation guide](https://www.swebench.com/SWE-bench/guides/evaluation/)
