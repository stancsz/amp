# E105: Calculator CALC-102 readback

## Result

A current Windows Calculator window was prepared to the task card's exact initial
state by entering `17 × 6 =`. Orbit's native Rust `uia-verify` command read the
unique `CalculatorResults` element and verified the exact UIA Name `Display is
102` against the same expected string.

The read-only route confirmed HWND `14031088`, owner/root PID `27900`, root HWND
`14031088`, and the unique element PID `67664`. A separate read-only UIA
enumeration of that HWND found exactly one descendant with AutomationId
`CalculatorResults` and reported PID `67664`; Orbit then checked that binding.
The report, exact command, exit code and executable hash are in
`runs/calc102-readback.json` (`runs/calc102-readback.json`). E105 did not launch
a new Calculator process or record a process creation time, so it makes no
fresh-instance claim.

## Limits

This is one live UIA observation. It does not verify the separate Clear action,
post-action state, saved/live parity, or performance. The native action gate
remains closed, and the current E096 support-09 task stays readback-unbound.

The task did not call a model provider. Calculator was left showing `102`.
