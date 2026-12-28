# Experiment074: test-only synthetic postcondition comparison contract

## Scope

Added a separate `PostconditionSpec` contract and deterministic comparison tests in `src/postcondition.rs` (`../src/postcondition.rs`). `main.rs` registers the module only under `#[cfg(test)]`; no CLI, Plan, simulation, action gate, or input backend uses it. The expected target, field, exact operator and value are harness-owned test inputs. The checker validates schema and identifiers before reading, then checks target, field, run, reset generation, sequence, monotonic freshness and exact value.

The `FixtureOracle` owns a small in-memory field map. Tests capture a baseline, update the fixture field, and read the current value back through the oracle. The oracle returns its own target identity and ignores the requested target when selecting state, so verifier identity checks still fail closed. This validates a harness-owned synthetic read path and comparison logic, but not E063 fixture loading, real application readback, a complete precondition/collateral-state contract, post-click verification, or live action safety.

## Results

- Seven new test functions cover invalid specs/no read, exact match, wrong value, target and field mismatch, unavailable oracle, pre-action/stale/future observations, and run/reset/sequence provenance.
- Windows MSVC Rust 1.95 offline checks passed: `cargo fmt --check --manifest-path experiments/rustfall/Cargo.toml`, `cargo clippy --locked --offline --manifest-path experiments/rustfall/Cargo.toml --all-targets -- -D warnings`, and `cargo test --locked --offline --manifest-path experiments/rustfall/Cargo.toml` (78 passed).
- SHA-256 for `src/postcondition.rs`: `C7C8608EAA7A20CB2134B0C3E4E2DB3B8247CCC291064427E57F2B494A93D9E1`.

## Limits and next check

Orbit actions remain blocked. The new module is test-only and its in-memory fixture is not an app oracle. Next, calibrate a complete precondition/postcondition contract against versioned fixture data, and keep real-app readback and target binding as separate work. No UI, provider call, or desktop action was used for this experiment.
