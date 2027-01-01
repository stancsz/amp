---
name: empirical-research
description: Test a consequential assumption, compare competing approaches or verify a claimed improvement before wider adoption.
---

# Empirical research

State the decision that depends on evidence. Check the proposal against known principles and goals first. Reject a clear constraint violation or revise the proposal before spending effort on a trial.

Identify the assumption most likely to change the decision. Predict what you would observe if it were wrong. Specify the success condition and unacceptable regressions before running the comparison.

Run the smallest authorized, reversible test that distinguishes the proposal from the current approach. Use the same representative inputs, environment and scoring rule. Include a difficult case. Confirm that the check exercised the intended behavior. Repeat noisy measurements when the variation could change the verdict.

For example, compare two search implementations on identical queries. Include a rare term found only in an old note. If the faster implementation misses it, investigate incomplete indexing before accepting the speedup.

Look for a competing explanation such as a warm cache, a skipped test or a biased sample. Check whether a counterexample would reverse your conclusion. Separate observations from interpretation and limit claims to the conditions tested.

- **Adopt** when the evidence meets the goal and preserves the guardrails.
- **Revise and retest** when a specific fix could resolve a shortfall.
- **Reject** when a constraint fails or the evidence contradicts the proposal.
- **Inconclusive** when the test cannot distinguish the options. Identify the next useful observation.

Report the baseline, result, verdict and enough detail to repeat the check. If testing is blocked, state what remains unverified. A proposed experiment is never a measured result.
