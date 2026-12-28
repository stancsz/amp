# Experiment091: typed UIA verifier boundary recheck

Status: preregistered positive and adversarial Calculator checks against the Rust binary with the typed independent-postcondition boundary.

- Binary SHA-256: `0E62FBFEDAC0C35039A4C09D46B1FF73CFDD92E7020EB03FBF01DF8F919D3D74`.
- Positive case uses HWND 14031088 / owner PID 27900, CalculatorResults element PID 67664, Name, expected `Display is 0`.
- Wrong HWND PID and wrong element PID must fail before reading Name. Wrong expected value must report `verified: false` and exit nonzero.
- No capture, input, provider call, app activation or cleanup.

This is a read-only recheck, not action execution.

## Result

All checks passed against the rebuilt binary. The correct Calculator UIA Name returned `verified: true`; wrong HWND PID and wrong element PID failed before reading the property; a wrong expected value returned `verified: false`, exit 2. There was no input, capture, provider call or action. Rustfall fmt, Clippy and all 95 tests pass, including new typed-postcondition ordering checks. The verifier remains read-only; the action backend is still absent and the stricter review gate stays closed.
