# Experiment 073: mockable one-click boundary audit

## Scope

This experiment records a source and offline test audit of the one-click boundary. It is not a native execution experiment. No desktop action was run and no production call site was added.

The boundary accepts an explicit opt-in, one parsed click, selected-window binding fields (HWND, PID, client width and height), separate mockable click-backend and `IndependentVerifier` traits, and fail-closed outcomes. Its policy checks reject plan rejection, cautions, invalid dimensions or click coordinates, gate-v2 review cases, target mismatch, unavailable verifier, backend errors, and verification mismatch/unavailable results.

## Blocking conditions

The current stricter local review check is `run_requires_review(plan, false)`. It flags every non-empty action plan. The boundary requires it to return false, so the current safe candidate click is stopped as `LocalReviewRequired` before target matching, verifier availability, or click-backend calls. This gate was preserved; the candidate gate does not override it.

The current `Plan` contains a click coordinate and label but no expected post-click application state. Window capture can provide pixels, but the project has no independent application-state postcondition verifier. A frame change alone would not establish that the requested task succeeded. No concrete Windows HWND/PID/geometry validation or Win32 input implementation is wired into the boundary. In the mockable contract, target mismatch and unavailable verifier are pre-click stops; backend errors and post-click verification mismatch/unavailable are reported after the click operation was attempted. A backend error still reports `click_backend_called: true`. Live execution therefore remains blocked.

## Focused test evidence

Windows Rust 1.95 MSVC offline locked test run: **71 passed, 0 failed**. Clippy with `--all-targets -- -D warnings` and `cargo fmt --check` passed.

Six focused tests cover the dormant boundary:

- `native_one_click_boundary_requires_explicit_opt_in` — no probes or click call without explicit opt-in.
- `native_one_click_boundary_keeps_stricter_review_gate_closed` — a gate-v2-approved safe click is still denied by local review, before target, verifier, or click calls.
- `native_one_click_boundary_blocks_rejected_cautious_and_invalid_target_inputs` — rejection, cautions, and invalid HWND prevent backend/verifier calls.
- `native_one_click_boundary_rejects_gate_cases_and_invalid_geometry` — destructive/gate-denied click, PID zero, client width zero, and out-of-bounds click are denied.
- `native_one_click_mock_dependencies_fail_closed` — mock target mismatch and unavailable-verifier preflight stop before clicks; a mock backend error increments its click-call count once and returns `click_backend_called: true`. Target probes remain separately counted from click calls.
- `native_one_click_verification_results_fail_closed` — mismatch and unavailable verification map to stopping results.

These tests exercise mock interfaces and pure policy checks only. They do not prove native target binding, OS input, app-state verification, or UI safety.

## Source integrity

The audited source was Orbit's main Rust module (`../src/main.rs`), SHA-256 `ffbe09a3cbc0cc97d510d47a1f163ae2facaba8681220c8973cf8c010b0e92ce`.
