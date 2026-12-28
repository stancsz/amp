# Experiment095: exact UIA transition precondition

Status: source implementation and offline checks passed. No live app, provider call, or input was used.

The typed UIA proposal now requires an exact initial value and a different exact expected value. The native read-only verifier requires the selected control to match the initial value before an action and uses the expected value for post-action verification. Empty, oversized, control-character, or equal initial/expected pairs are rejected. The model prompt describes both values as candidate data and says the task contract remains authoritative.

Windows with Rust 1.95 MSVC, from experiments/rustfall:

- cargo fmt --check passed.
- cargo test --offline --locked passed 99/99 tests.
- cargo clippy --offline --locked --all-targets -- -D warnings passed.
- cargo build --offline --locked passed.
- No `uia-verify` live command was run for this change; E090/E091 remain the latest live Calculator command checks.

This narrows the pre/post verifier semantics, but the candidate still comes from the model. The task-owned E094 resolver remains test-only and is not passed to the native verifier or one-click boundary. There is no UIA Invoke backend, no production action call site, and every action plan remains locally review-blocked. A correct start and end value alone also does not prove the intended action occurred without a bound task contract and fresh sequence evidence. Native execution, bounded multi-step action, four-app coverage, and the Skydive/Freefall comparison remain open.
