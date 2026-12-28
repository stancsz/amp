# E117: bounded three-event synthetic sequence

## Protocol

E117 extends the E111 verifier evidence with a distinct frozen three-step contract. The test-only synthetic run applies three typed `uia_invoke` events to three ticket records under one target, run, and reset generation. It requires one fresh synthetic state snapshot after each event, with matching target/run/reset/sequence, the expected record value, and the full expected state including unchanged distractor records.

The task-card benchmark proposal's bounds are enforced together: at most three events and a 60,000 ms total deadline. The accepted freshness budget is 1,000 ms for each event-to-readback interval. The exact 60,000 ms deadline boundary is accepted; 60,001 ms is rejected.

## Result

The frozen contract is in `fixture.json` (`fixture.json`); implementation is `bounded_sequence.rs` (`../src/bounded_sequence.rs`). Eight deterministic offline tests passed:

- Three control events with a fresh synthetic state snapshot after each event verify.
- A fourth event is rejected even when the run claims the expected final state.
- A deadline overrun, stale snapshot, or wrong snapshot state is rejected.
- A wrong control or operation is rejected even when the full final state equals the expected state.
- Wrong run/reset/target on event or snapshot, sequence mismatch, and missing snapshot are rejected.
- A transient distractor change is rejected even when the final state later recovers.
- The exact deadline boundary is accepted.
- Duplicate control IDs and frozen state/step inconsistencies reject the contract.

The Rustfall module is compiled only for tests. Snapshots come from synthetic test records, not an independent live oracle. The module does not invoke UI Automation, a browser, a provider, or any native input backend. It proves deterministic bounded verification policy, not action execution or a live task.

## Verification and limits

Focused command: `cargo +1.95-x86_64-pc-windows-msvc test --manifest-path experiments/rustfall/Cargo.toml --locked --offline bounded_sequence::tests` (8/8 passed). Full Rustfall Windows MSVC checks passed on Rust 1.95: format, Clippy with `-D warnings`, all 138 tests, and build. `python tests/archive.py` also passed (53 records).

SHA-256: `fixture.json` `7f32571a4ee688461838d2100bd194d4291faef7e457b08753c3022cb05baf7f`; `src/bounded_sequence.rs` `4c12da38283372e451b6c6779acc41d17f6504d9414dbea301da9dd53f9cf047`.

E117 does not add a production loop, a UIA Invoke implementation, process-instance identity, or real-app post-action evidence. See [E116](../../../docs/research/2026-12-22-orbit-e116-trusted-action-spec/README.md) for trusted action-spec resolution and [E118](../../../docs/research/2026-12-22-orbit-e118-action-intent-binding/README.md) for typed model-intent matching. The next open dependency is fresh task/run/reset- and process-instance-bound evidence through the boundary.
