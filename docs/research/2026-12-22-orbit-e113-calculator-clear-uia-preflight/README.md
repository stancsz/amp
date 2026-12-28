# E113: Calculator Clear UIA preflight

## Result

A read-only inspection of the existing visible Calculator HWND (`14031088`) found a UIA root named `Calculator` owned by PID `27900` (`ApplicationFrameHost.exe`). Its .NET UIA descendant tree contained seven host-shell elements, including Minimize/Maximize/Close. Neither RawView nor ControlView exposed a `Clear` element or `CalculatorResults`; both walks returned eight nodes including the root, all owned by PID 27900. A desktop UIA search for Calculator app PID `67664` returned zero elements. PID 67664 did own a separate visible `Windows.UI.Core.CoreWindow`, but that UIA root had zero descendants. A second visible ApplicationFrameWindow owned by PID 27900 was titled `Settings` and had zero descendants.

Orbit's native `task-verify` was run three times from 03:34:55 to 03:39:41 UTC and exited 2 each time with `no UIA element found with AutomationId CalculatorResults`. The third run pins the debug executable SHA-256 and relevant source/catalog hashes in `runs/metadata.json` (`runs/metadata.json`). The raw selected-HWND, RawView/ControlView, app CoreWindow, host-window inventory, and failure records are in `runs/` (`runs/`). E113 did not obtain a current exact readback through the selected-HWND UIA path. The earlier E112 exact readback remains historical evidence from 03:17 UTC; E113 does not replace it.

An OS-level check at 03:45 UTC, after the three failed readback attempts, found the Calculator CoreWindow cloaked (`DWMWA_CLOAKED=2`) and `Get-Process Responding` false, while the Calculator ApplicationFrameWindow was visible, uncloaked, and responsive. These later observations do not establish suspension or explain the earlier failures. Process-only metadata still found PID 67664 as `CalculatorApp.exe` under the Microsoft Calculator package path. No unique Clear binding was established. The difference from E085/E112 remains unexplained; Clear remains unbound.

## Limits

This preflight did not activate the app, send input, invoke a UIA pattern, capture pixels, or call a provider. It did not attempt an action. Process metadata corroborates process continuity but cannot restore the absent current UIA element mapping. The next step is a read-only diagnosis of the Calculator UIA provider/tree before another task verification.
