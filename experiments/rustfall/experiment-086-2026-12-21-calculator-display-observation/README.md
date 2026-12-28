# Experiment086: Calculator display observation

Status: preregistered one saved-window observation of the existing Calculator session, using the E085 UIA process binding.

## Frozen trial

- Target: visible Calculator HWND 14031088. E085 linked its unique CalculatorResults UIA element PID 67664 to the AUMID-launched CalculatorApp process; the host root PID is 27900.
- Before capture, require the same process creation identities, one visible non-minimized Calculator HWND, exactly one visible CalculatorResults control, display Name `Display is 0`, and no visible History content controls. Read no other UI text.
- Capture the selected window once with Orbit. The saved image includes the full Calculator window; do not capture if History content is visible or the target identity changes.
- At most one local `qwen3.5:4b`/2048 `describe-preview` call. Task: `Read the visible Calculator display. Return only the exact displayed value text.` Expected model summary: `0`.
- Reread only the CalculatorResults Name after inference and require `Display is 0`.

## Acceptance

Exact model summary `0`; UIA display Name `Display is 0` before and after; zero proposed actions, cautions and executed actions; capture belongs to the E085-bound Calculator HWND; one dispatch maximum; no input. Stop on any identity, history privacy, baseline or postcheck mismatch. Never terminate processes.

## Result

Run 001 passed semantic display recognition and independent UIA readback, but failed exact-format acceptance. The model said the display shows 0, then added details about Standard mode, memory buttons and calculator functions. It proposed no actions or cautions and executed none. UIA before and after returned `Display is 0`; there was no input. One dispatch only; no same-run retry. Cost is unknown. See result-summary.md (`result-summary.md`).
