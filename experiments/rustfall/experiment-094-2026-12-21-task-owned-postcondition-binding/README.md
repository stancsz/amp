# Experiment094: task-owned postcondition binding

Status: test-only contract resolution and baseline checks passed. No input, provider, live app, or production action route was used.

## Contract decision

A valid Plan.postcondition remains candidate data. bind_ui_proposal accepts it only when an explicit frozen task contract exists and the candidate's AutomationId, property source, and exact expected value match that contract. Missing contract, missing candidate, malformed contract, unchanged initial/expected state, or a candidate mismatch denies binding.

The test-only verifier now requires the baseline field value to equal the frozen initial state before reading the oracle. It also requires the frozen initial and expected values to differ. This prevents an already-satisfied postcondition or unrelated starting state from being called a successful transition. The synthetic fixture test maps the frozen support-09 status field to a test AutomationId; that mapping is not live UIA evidence.

## Verification

Windows, Rust 1.95 MSVC, from experiments/rustfall:

- cargo fmt --check passed.
- cargo test --offline --locked passed 99/99 tests.
- cargo clippy --offline --locked --all-targets -- -D warnings passed.
- cargo build --offline --locked passed.
- python tests/archive.py passed from the repository root: 53 records, 52 dispatches, 50 completions.

Tests verify missing contract/proposal and mismatched UIA identity/source/value stop before any oracle read; exact fresh transition verifies; a baseline other than the task's initial value stops before reading; wrong target/field/value, run/reset, stale/future, unavailable and invalid cases remain fail-closed.

## Limits

This resolver and its fixture oracle are under cfg(test); neither is connected to Orbit's one-click boundary or native UIA reader. No backend is called, no UIA AutomationId is proven for a real app, and the existing runtime review gate remains closed. Next work must promote a versioned task-owned contract into the production boundary, bind it to a registered task and resolved target, and implement a narrowly scoped native UIA Invoke action only after an explicit authorization and fresh independent readback can be proven. The <=3-event/60-second loop and all comparator/four-app benchmarks remain open.
