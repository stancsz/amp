# E112: task-verify freshness evidence

## Result

After adding a catalog-owned monotonic freshness budget to `task-verify`, one read-only run against the visible Windows Calculator returned the exact catalog value `Display is 102`. The schema v2 result reports a 1,000 ms budget, `age_ms: 0` (elapsed age is floored to whole milliseconds, so this means less than 1 ms at result construction), and `fresh: true`. It reports `action_control: unbound`, `action_route_enabled: false`, and `executed_actions: 0`.

The raw result and run metadata are in `runs/task-verify.json` (`runs/task-verify.json`) and `runs/metadata.json` (`runs/metadata.json`). The metadata pins the executable, `main.rs`, `task_contract.rs`, `ui_verifier.rs`, and E107 catalog by SHA-256. A process-only check recorded `runs/process-identity.json` (`runs/process-identity.json`): PID 67664 was `CalculatorApp`, with the same creation time recorded in E085 and an image path under the Calculator package. E085 previously linked that PID to the unique `CalculatorResults` descendant. This is corroborating process continuity, while the current schema v2 `task-verify` supplies the current HWND/root/element relationship. This is one current readback, not a repeated reliability or latency measurement. `age_ms` is a monotonic age sampled while constructing this CLI result; it does not authorize an action later. A same-process action caller would need to recheck the carried monotonic evidence at its own boundary.

## Verification

Windows 11 Home, Rust `1.95-x86_64-pc-windows-msvc`, offline with a fresh `CARGO_HOME`:

- `cargo +1.95-x86_64-pc-windows-msvc fmt --check` — passed
- `cargo +1.95-x86_64-pc-windows-msvc clippy --offline --locked --all-targets -- -D warnings` — passed
- `cargo +1.95-x86_64-pc-windows-msvc test --offline --locked` — 121 passed
- `cargo +1.95-x86_64-pc-windows-msvc build --offline --locked` — passed
- `orbit task-verify 14031088 27900 67664 calc102-initial-display` — exit 0; exact readback and freshness passed

The test suite covers invalid freshness limits, the inclusive budget boundary, expired evidence, and a future timestamp. This run did not send desktop input, invoke a provider, or verify the Clear transition. The production action route remains disabled.

## Limits

The supplied HWND and process IDs are checked against current UIA root and element identity, but this evidence does not authenticate executable/package identity or guarantee process creation-time continuity. Historical E108 results predate freshness reporting and remain unchanged.
