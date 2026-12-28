# Experiment083: Notepad TEST-083 observation

Status: preflight stopped before capture or dispatch. Use only the generated fixture at `fixtures/note-083.txt`. No existing Notepad document content was inspected and no screen was captured; only its window title prefix was checked. No UI input or provider call occurred.

## Frozen case

- Bytes: `Case ID: TEST-083` + CRLF + `Status: Pending`, no BOM and no final newline; 34 bytes, SHA-256 `973fd92ead9083e24b2c4ff3b210dbcfcc4fe044422652b94d1056235807859e`.
- Notepad entry point: `C:/Windows/System32/notepad.exe` (SHA-256 `2d0b3948c1edc5c6a1d1f3e3658613252cfbbfa1b98b46cb7cc8e5bf2efb158f`).
- Orbit binary: `experiments/rustfall/target/debug/orbit.exe` (SHA-256 `f5d5043b5b8c7b8a32e98f99784555a44527aad23aadcf73ff4afdc7e90633b7`).
- Target gate: only a new visible, nonminimized HWND owned by the exact launched process identity (PID + creation time), whose command line includes the exact resolved fixture path and whose window title uniquely matches `note-083.txt`, may proceed. If launch delegates to an existing process, exits, or yields an ambiguous window, stop without capture, dispatch, or cleanup of the existing app.
- Oracle: independent Windows UI Automation TextPattern or ValuePattern must read exactly `Case ID: TEST-083` and `Status: Pending` before and after observation; the fixture bytes/hash must remain unchanged.
- Route after oracle preflight: one target-window capture, then one local `qwen3.5:4b`/2048 `describe-preview` call using a one-item `{record_id,status}` summary contract. Require exact TEST-083/Pending, zero actions/cautions/execution, unchanged file and UIA text, and verified cleanup of only an experiment-owned process.

## Stop conditions

Stop before provider dispatch on target identity drift, delegation, extra or ambiguous windows, unavailable UIA text, UIA/file mismatch, changed bytes, unsupported pattern, or timeout. Do not send keyboard/mouse input, invoke UIA actions, or kill an existing/shared Notepad process.

## Preflight result

The fixture, Notepad entry point, Orbit binary, and protocol pins matched. Launching the fixture produced a new process whose command line contained the exact fixture path, but that process had no main-window handle after two waits. One pre-existing Notepad process remained separate. A later title-prefix check on that pre-existing window matched the fixture basename, consistent with the system routing the file into the shared Notepad window. The target-binding gate therefore failed before UIA text inspection, capture, or inference. Cleanup stopped only the new no-window process after PID, command line, creation-time, zero-window, and zero-child checks; the pre-existing process was verified still running. No document text was read and the fixture file bytes were unchanged. The fixture may remain open in the existing window. The machine-readable result is in `launch-preflight.json`, `activation-check.json` and `cleanup-postcheck.json`; these files include local process identifiers.

E083 remains unverified for UIA and has zero provider dispatches. A separate Notepad window and independent TextPattern/ValuePattern readback are required before another run.

This is an observation-only pilot. It does not establish action execution or post-action verification.
