# E111: offline synthetic control transition

## Result

E111 adds a fresh opaque synthetic fixture for one `OPEN` → `RESOLVED` status transition. Its test-only verifier requires the exact target, record, control, operation, one event, sequence +1, unchanged distractors, stable run/reset identity, a non-preexisting baseline, and a readback no older than the fixture's 1,000 ms freshness limit. The exact 1,000 ms boundary passes; 1,001 ms and a future timestamp fail.

Five focused tests passed. The positive synthetic event verifies. A wrong-control event is rejected even when the final state equals the expected state. Other tests reject missing/extra events, wrong operation/target, stale or future evidence, changed run/reset identity, pre-existing success, invalid fixture shape, and changed distractors. Raw output and hashes are in `runs/test-output.txt` (`runs/test-output.txt`) and `runs/metadata.json` (`runs/metadata.json`).

## Verification

Windows 11 Home, Rust `1.95-x86_64-pc-windows-msvc`, offline with a fresh `CARGO_HOME`:

- `cargo +1.95-x86_64-pc-windows-msvc clippy --offline --locked --all-targets -- -D warnings` — passed
- `cargo +1.95-x86_64-pc-windows-msvc test --offline --locked` from `experiments/rustfall` — 126 passed
- `cargo +1.95-x86_64-pc-windows-msvc build --offline --locked` — passed
- `cargo +1.95-x86_64-pc-windows-msvc test --manifest-path experiments/rustfall/Cargo.toml --offline --locked synthetic_transition::tests -- --nocapture` — 5 passed

The first focused test command ran from the repository root without `--manifest-path` and selected the wrong package, producing zero matching tests. That output is preserved as `runs/root-filter-miss.txt` (`runs/root-filter-miss.txt`); the correctly scoped follow-up uses the Rustfall manifest and passed all five tests.

## Limits

This is test-only synthetic evidence. It did not observe a browser or application, establish HTML-ID-to-UIA mapping, send input, or enable native action execution. E063 and E075 remain unchanged. Synthetic acceptance does not establish real-application transition behavior.
