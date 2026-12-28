# Experiment092: typed UI postconditions in Orbit plans

Status: source-level integration and offline checks passed. No provider or live-app calls were made.

## Change

`UiPostconditionSpec` now serializes as a strict typed object containing `automation_id`, `source`, and `expected`. The model cannot supply a process ID: the selected runtime binding carries the trusted UI element PID, alongside the HWND owner PID. Plan normalization preserves the spec; validation rejects an action plan without one and rejects malformed specs even when there are no actions. The action-mode prompt now describes the required shape. The dormant one-click boundary validates the spec before target/verifier probes, and `NativeUiaVerifier` uses the trusted target element PID.

## Verification

On Windows with Rust 1.95 MSVC, from `experiments/rustfall`:

- `cargo fmt --check` passed.
- `cargo clippy --offline --locked --all-targets -- -D warnings` passed.
- `cargo test --offline --locked` passed 96/96 tests.
- `cargo build --offline --locked` passed.
- Binary SHA-256: `82BA6B9C16D43C448719734E2BC05335CE1924629D769C4D43CC5DABC52EFD34`.

From the repository root, `python tests/archive.py` passed: 53 records, 52 dispatches, 50 completions. `git diff --check` passed with existing CRLF warnings.

## Limits

The native verifier is still not wired to a production action route. Candidate postconditions are model-supplied and have shape validation only; task-to-postcondition semantic authorization remains open. No native input, bounded multi-step behavior, app change, fresh UIA E092 live run, Skydive/Freefall comparison, or four-app benchmark is claimed. E090/E091 remain the last live Calculator verifier checks.
