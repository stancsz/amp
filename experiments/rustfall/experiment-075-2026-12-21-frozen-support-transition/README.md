# Experiment075: frozen support-09 synthetic transition contract

## Scope

Added a versioned `postcondition-bindings.json` (`postcondition-bindings.json`) sidecar and test-only adapter in `src/transition.rs` (`../src/transition.rs`). The adapter hashes the included E063 `frozen-cases.json` bytes and requires that digest to match both the sidecar and frozen protocol before it maps `support-09` to the synthetic Support Desk fixture and CS-8164 status field. A negative test appends a byte and confirms the unchanged declarations are rejected. Historical E063 files remain unchanged.

The adapter derives both complete state maps from the frozen E063 case. It checks the unique target row against `initial_status`, derives the postcondition from `changed_status`, and carries all three distractor records into the full-state comparison. The harness takes an initial snapshot, applies a synthetic status transition, records the event and reads its in-memory state. Verification requires the same run/reset, exactly one event, sequence +1, CS-8164 `RESOLVED`→`OPEN`, a fresh capture and exact equality for the full record map.

`transition` is declared only under `#[cfg(test)]`. It does not call the model, CLI, desktop, provider, or native input path. The test validates a synthetic harness contract; it does not establish real-app readback or safe post-click execution. The contract freezes one status transition and one final state, without verifying actual Windows input.

## Results

- Nine transition tests pass: source-byte hash integrity and byte-tamper rejection, strict sidecar fields, frozen sidecar/catalog mapping, one valid transition, collateral-field mutation, missing/duplicate/wrong-target events, wrong event sequence, wrong initial state/target, and run/reset/freshness failures. The stale-capture case is after `not_before`, so it isolates the maximum-age check.
- Windows MSVC Rust 1.95 offline checks passed: `cargo +1.95-x86_64-pc-windows-msvc fmt --check --manifest-path experiments/rustfall/Cargo.toml`, `cargo +1.95-x86_64-pc-windows-msvc clippy --locked --offline --manifest-path experiments/rustfall/Cargo.toml --all-targets -- -D warnings`, and `cargo +1.95-x86_64-pc-windows-msvc test --locked --offline --manifest-path experiments/rustfall/Cargo.toml` (87 passed).
- The read-only E063 `audit()` check returned `validated: true`, 30 planned cases and no problems. The frozen catalog SHA-256 is `6942FF8F88C5D883B080991E3A1DBE8C72D0796611EE1CC2EE3C6EACCD480505`, matching both its frozen protocol and this sidecar.
- SHA-256 for `src/transition.rs`: `E934D517386AF47DD0630DF71BB1E8E5BA87C65F24AEB9693C46F315CFACDA10`.

## Limits and next check

This remains synthetic, test-only evidence. The sidecar covers one E063 case; the four real-app cards still need separate frozen manifests and calibrated oracles. The test does not prove that a native action generated the event, validate HWND/PID/geometry, or read an actual application. Keep the Orbit action gate closed. Next, build a clearly labeled support-09 compatibility smoke pack with route-facing prompt/input separated from evaluator labels; it cannot count as a new holdout because E063 already exercised this case. Then plan independent real-app oracle work.
