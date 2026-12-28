# Experiment084: Calculator display observation

Status: blocked. Run 001 stopped before UIA/content/capture. Run 002 failed the required process-to-window identity binding before capture or inference. During a subsequent read-only tree check, the display UIA Name was read despite that failed gate; this deviation is recorded below.

## Frozen trial

- App: Microsoft.WindowsCalculator version 11.2607.0.0, AUMID Microsoft.WindowsCalculator_8wekyb3d8bbwe!App, CalculatorApp.exe SHA-256 f26a20f8bd65fd23f9a7cf13145a52b01f37beb51962a7aa3b7892eb7894b242. The package manifest supports multiple instances, but that does not by itself prove a unique display HWND.
- Orbit: debug binary SHA-256 f5d5043b5b8c7b8a32e98f99784555a44527aad23aadcf73ff4afdc7e90633b7.
- Expected fresh display: 0.
- Independent oracle planned: one exact UI Automation TextPattern or ValuePattern read from the unique Calculator display before and after observation.
- AUMID run 002 rechecked that no Calculator process/window existed, then launched the AUMID. It recorded a new `CalculatorApp` PID 67664 with HWND 0, but the visible Calculator HWND 14031088 belonged to `ApplicationFrameHost` PID 27900. The required exact process-to-window identity binding failed.
- After the binding failure, a read-only UIA tree check was performed on HWND 14031088. It inspected control types, AutomationIds, visibility and child counts; the tree showed no visible History contents. It also read the `CalculatorResults` control's Name once as `Display is 0`. The control did not support ValuePattern. No input was sent.
- No target capture or model dispatch occurred. No independent post-observation UIA read occurred. Acceptance was not met. No process was terminated because ownership of either current process was not established.

## Stop conditions

Stop before capture or inference if an existing Calculator process appears, target HWND/PID is ambiguous, UIA cannot read one display control, or baseline is not exactly 0. Do not send input or change Calculator state. Do not close or terminate a pre-existing process. The run-002 binding gate failed; the later display Name read was an unplanned deviation and does not repair the failed binding.

The direct executable attempt (run 001) produced a nonvisible handle and UIA FromHandle failed, so it is recorded as blocked with no content read, capture or dispatch. Run 002 also remains blocked. This pilot does not test live change, action execution or post-action verification.
