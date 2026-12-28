# Experiment085: Calculator AUMID to window metadata audit

Status: preregistered for one read-only metadata check of the existing E084 Calculator session. No app activation, UI text read, screenshot, provider call, input, or process termination is allowed.

## Frozen check

- Source session: E084 run `e084-calc-display-002` and its launch artifact.
- App identity: Microsoft.WindowsCalculator_8wekyb3d8bbwe!App, package version 11.2607.0.0.
- Candidate launched app process: PID 67664, created during E084 AUMID activation.
- Visible Calculator HWND: 14031088, owned by ApplicationFrameHost PID 27900.
- Read only OS/process metadata and UIA `ProcessId`/AutomationId/control type for the root and unique `CalculatorResults` element. Do not read Name, Value, TextPattern, image pixels, or any other content.

## Acceptance

Pass only if current process creation identities still match E084 and UIA metadata provides a unique OS-backed relationship from the visible Calculator root/display to PID 67664 or its package identity. A title match, process co-occurrence, or provider relation to the hosting PID alone is insufficient. Stop on missing or ambiguous metadata. No UIA content, capture, inference, input, or cleanup is permitted.

## Result

Passed the metadata binding gate. The visible HWND UIA root reported host PID 27900, while the unique `CalculatorResults` element reported PID 67664. The process remained present with its E084 creation time and executable under the Calculator package install directory. This is an OS/UIA metadata relationship from the visible Calculator tree to the AUMID-launched app process. No UI text, screenshot pixels, provider, input, or cleanup was used.
