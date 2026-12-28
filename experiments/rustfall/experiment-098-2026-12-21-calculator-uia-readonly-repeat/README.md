# Experiment098: Calculator UIA read-only repeat

Status: one live read-only repeat of E090's Calculator display check. No input,
capture, provider request, activation, or cleanup was performed.

## Frozen target and check

- HWND `14031088`, owner PID `27900`
- Unique UIA element `CalculatorResults`, element PID `67664`
- Read `Name` and require exact `Display is 0`
- Use the already built Orbit `uia-verify` binary

## Result

The current window passed the identity checks and returned:

```json
{"hwnd":14031088,"hwnd_owner_pid":27900,"root_process_id":27900,"root_hwnd":14031088,"element_process_id":67664,"automation_id":"CalculatorResults","control_type":50020,"source":"name","actual":"Display is 0","expected":"Display is 0","verified":true}
```

The command exited 0. The repeat is preserved in `runs/positive.stdout.json`
with command, executable SHA-256, exit code, and no-input/no-capture/no-provider
flags in `runs/report.json`. The binary SHA-256 was
`51c1f6034c1cfe5647b8355954cc4e40b13fe093d29bc5f0294844e5e1263c68`.

This confirms the same read-only UIA path is still available at this check. It
does not establish a screen transition, compare a saved frame with a live
frame, or complete real-app card CALC-102; that card's frozen starting display
is `102`. No Calculator input was sent.

## Limit

This repeat reuses E090's identity and expected value. It is not an independent
task replicate or a benchmark result for the four-app action/verification
scope. The native action route remains blocked.
