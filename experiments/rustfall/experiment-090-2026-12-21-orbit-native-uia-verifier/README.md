# Experiment090: native Rust UIA verifier

Status: preregistered live validation of Orbit's new read-only Windows `uia-verify` command against the existing Calculator display.

## Frozen checks

- Binary: Rustfall debug Orbit after adding the native verifier.
- Target: visible Calculator HWND 14031088; HWND owner PID 27900; unique `CalculatorResults` UIA element PID 67664; source `name`; expected `Display is 0`.
- Positive check: exact identity and value must return `verified: true`.
- Adversarial checks: substitute wrong HWND owner PID and wrong element PID; both must stop before reading the expected value. Substitute a wrong expected display string; it must return `verified: false` and a nonzero status.
- No UI input, capture, provider, app activation or cleanup.

## Acceptance

Positive read passes; owner PID mismatch is rejected before UIA; element PID mismatch is rejected before Name/value access; exact value mismatch is reported false; no input is sent. This validates one read-only Calculator path, not all app controls and not native action execution.

## Result

All frozen checks passed. The positive read returned exact `Display is 0` with `verified: true`. Wrong HWND owner PID and wrong UIA element PID both returned exit 2 before reading the display property. The wrong expected value returned the actual UIA Name with `verified: false` and exit 2. No input, capture, provider call or action execution occurred. This proves one Calculator Name-property path; ValuePattern/TextPattern and other apps remain unverified.

Rustfall unit tests cover unique/missing/duplicate/wrong-process control matches and exact comparison without normalization. Full offline MSVC tests passed 93/93; Clippy and build passed. Binary SHA-256: `46C75800ECF43BA067D6A2654201061822F4F7245CC28CDE090B8582E01B7F87`.
