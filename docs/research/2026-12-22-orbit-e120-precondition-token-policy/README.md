# E120: one-use action precondition policy

## Goal

Make the dormant action boundary require a single-use, monotonic precondition token after it resolves the catalog action and exact model intent, but before any target or verifier probe.

## Change

`ActionPreconditionToken` is private, non-serializable, and non-cloneable. Its validator compares the pinned action spec and intent with a typed postcondition, selected HWND/root/owner/element identities, exact readback field/source/value, separate action-control ID/type/enabled state, owner and element process stamps, trusted run/reset/baseline sequence, catalog freshness budget, and max event count. It consumes the token on the first validation attempt.

The only current token constructor is a synthetic test helper. E121 later adds a bounded live UIA control scan and pins Calculator's distinct `clearButton` mapping, but it does not mint tokens or supply process/run/reset provenance. Production process/run evidence providers do not exist, and no production caller can mint or pass a token. The boundary remains behind `LocalReviewRequired`; no backend or verifier probe is admitted.

## Verification

- Exact synthetic token passes the pure checks at the inclusive 1,000 ms freshness edge and cannot be reused.
- Stale token, mismatched control ID, reset generation, process stamp, or unbound E119-shaped control stop before all target/verifier/click calls.
- A complete synthetic token reaches `LocalReviewRequired` with zero calls.
- The current E107 CALC-102 readback contract stops at `TrustedActionUnavailable` because its action control is unbound, even when a model supplies a candidate `Clear` intent.
- Focused token policy and boundary tests passed, including the E119/CALC-102 unbound action control rejection.
- Rustfall Windows MSVC offline verification: format check, Clippy with `-D warnings`, all 146 tests, and build passed using Rust 1.95 and a fresh temporary `CARGO_HOME`.
- Root Windows MSVC verification: format check, Clippy, and 9 tests passed. `python tests/archive.py` passed (53 records); `git diff --check` found no whitespace errors (only existing CRLF conversion notices).

## Limits and next step

This tests fail-closed policy shape, not evidence-backed minting. The process stamps and run/reset context in tests are synthetic; they are not authenticated OS process creation/image/package evidence or a trusted harness generation. They are compared as separate values, not attached to the readback observation, and process images are not checked against catalog app identity. Readback fields are not minted by consuming the private monotonic `TaskReadbackEvidence`; action-control evidence is not passed from E121's UIA scan into the token; readback/control timestamps are not independently established. E119 and E121 JSON cannot become a token. Next, implement a constructor that consumes current `TaskReadbackEvidence`, binds the independently obtained action-control UIA evidence, and obtains process-instance and run/reset provenance from trusted sources. Keep all input disabled until those providers and a live post-action verifier are in place.

Sources: boundary/token model (`../../../experiments/rustfall/legacy/src/main.rs`), catalog-owned action spec (`../../../experiments/rustfall/legacy/src/task_contract.rs`), [E119 current Calculator readback](../../../experiments/rustfall/experiment-119-2026-12-22-calc102-current-readback/README.md), [E121 Calculator Clear control discovery](../../../experiments/rustfall/experiment-121-2026-12-22-calc102-uia-clear-control-discovery/README.md).
