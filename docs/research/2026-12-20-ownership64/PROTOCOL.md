# Decision ownership on eight upstream fixes

Frozen before dispatch. Follow [the matrix](../2026-12-20-workflow/next.py).
Run the directed paths first, then split one decision at a time. The cyclic
positions identify the planned rows. Dependency order and directed priority
override wall-clock counterbalancing. Reuse identical prefix decisions. Fresh
subscription requests receive public code, the same brief and explicit artifacts.
No workspace access, private reasoning, paid endpoint or live CI.

[Tasks and execution](bench.py) fix the parent, target and upstream test
selection. Every parent must fail and every upstream fix must pass the same
selection. The upstream fix and test source stay outside model prompts.
Start with Astra's decomposition, method and executable regression design.
Luna implements the method. Direct Astra shares the first two decisions and
test. Solo Luna owns every stage. A changed decomposition propagates into
method, code and test. A changed method propagates into code and test.
Changing test design holds code fixed. Design runs independently of code.

Measure first-pass and final upstream green per task, plus a stronger joint
gate requiring a generated pytest check red on parent, green on reference and
green on candidate. Inspect red failures for relevance. Empty selections,
collection errors and unusable code do not pass. Never expose generated
tests to the upstream run. On upstream failure give the assigned diagnostician
the failed patch and a compact failure report. The implementation owner gets
one repair with that guidance. Compare diagnosis only on identical failures.
A passing patch skips recovery. No retries for quality.

Release is a separate blind comparison on the same shuffled slate of initial
directed and direct proposals plus unchanged code, without scores or authors.
Pick one by behavioral adequacy and maintainability or hold. Score selection
against upstream checks, distinguish justified holds and report ties separately.
Do not credit another arm's patch as delivery. Count losses and gains separately
relative to directed. Eight correlated task blocks cannot establish general
superiority or isolate model randomness. Prior exposure to public fixes is possible.

At most 8 × (2 decompositions + 4 methods + 5 implementations + 5 tests
+ 6 diagnoses + 7 repairs + 2 reviews) = 248 stage requests and one final
judgment. Reserve before dispatch. Hard ceiling 280 calls and 120 minutes.
No automatic repeat of an ambiguous dispatch. Model code only runs inside
disposable isolated containers. Keep the installed skill and runtime unchanged.
