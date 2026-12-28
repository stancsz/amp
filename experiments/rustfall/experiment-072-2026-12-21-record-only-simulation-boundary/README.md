# Experiment 072: recording-only simulation boundary

## Purpose

Document the bounded simulated plan path added to Orbit. This is a local software boundary check, not a desktop-action experiment. It records how an admitted parsed plan would be handled and never sends OS input.

## Interface and behavior

`orbit simulate-plan IMAGE PLAN.json TASK...` defaults to `ObserveOnly`: it records no steps, does not call the verification callback, and reports `executed_actions: 0`.

`orbit simulate-plan IMAGE PLAN.json TASK... --record-only` explicitly enables recording-only simulation. The command loads the image and plan, validates it, then stops on explicit rejection, cautions, or a gate-v2 failure. It does not apply the stricter `local_review_flag`; tests show a gate-v2-passing single click can still carry that separate review flag. Because this path only records and never sends input, the result is simulation evidence only. Eligible steps are bounded by a default maximum of 3 and 60,000 ms. Each recorded step has a verification status supplied by the input JSON. A mismatch or unavailable status stops the simulation. The CLI reads `verification_results` from the caller-supplied plan file; these are scripted values, not application readbacks or independent verification. `executed_actions` remains zero in every result.

The current gate-v2 rejects multi-action plans. Therefore the current accepted CLI plan can record at most one action, even though the simulation limit is three steps. No native input backend, click, typing, keypress, scroll, or live/watch behavior was added or changed by this feature.

## Verification run

On Windows with installed Rust 1.95 MSVC toolchain:

- `cargo fmt --manifest-path experiments/rustfall/Cargo.toml --check` — passed.
- `cargo +1.95-x86_64-pc-windows-msvc clippy --offline --locked --manifest-path experiments/rustfall/Cargo.toml --all-targets -- -D warnings` — passed.
- `cargo +1.95-x86_64-pc-windows-msvc test --offline --locked --manifest-path experiments/rustfall/Cargo.toml` — 65 passed, 0 failed.
- `cargo +1.95-x86_64-pc-windows-msvc build --offline --locked --manifest-path experiments/rustfall/Cargo.toml` — passed.
- Fixture-backed CLI smoke — default mode reported `ObserveOnly`, 0 steps and 0 executed actions; explicit `--record-only` reported `Simulate`, one recorded click with scripted `verified`, and 0 executed actions.

Focused unit coverage checks observe-only default, fail-closed rejection/caution/gate cases, mismatch and unavailable verification stops, timeout and zero-step limits, and input parsing. The current test suite and smoke confirm recording behavior only; they do not prove application-state verification, native execution, or end-to-end UI safety.

## Source

Implementation: Orbit CLI and simulation boundary (`../src/main.rs`).
