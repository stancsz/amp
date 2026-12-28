# E119: current Calculator CALC-102 readback

## Goal

Check whether the currently visible Calculator window can provide a fresh, catalog-bound read of CALC-102 after the earlier UIA preflight failures.

## Run

The Calculator window was selected from the returned app/window inventory and refreshed after activation. Its visible display showed `17 × 6 = 102`; the generic computer-use accessibility tree was empty. The current window handle and process IDs were read from the selected Calculator target and matched to the foreground host and packaged Calculator process. No key, mouse, or UIA action was sent, and no model inference ran.

Command:

```powershell
.\experiments\rustfall\target\debug\orbit.exe task-verify 14031088 27900 67664 calc102-initial-display
```

The pinned catalog returned one exact `CalculatorResults` readback: `Display is 102`, `verified: true`, freshness age `0 ms` against a `1000 ms` budget. The full JSON result is in `readback.json` (`readback.json`). It records HWND owner PID `27900`, UIA element PID `67664`, root HWND/PID, AutomationId, control type, source, value and freshness. These PIDs and HWND match the E112 window/process IDs, so this is a later read of the same window, not an independent app-instance sample.

Provenance at the run: repository `HEAD` was `a365c410cc8ffdf3aa26a02877a4d88ee6f5674b`; the local debug binary SHA-256 was `AFC890189CF257F7B59DD0C3A1BD9CC0DC4B33C00B22D3E6C3A49DBA307FE007`. The pinned CALC-102 catalog is `experiment-107-2026-12-22-calc102-readback-catalog/task-ui-contracts.json`, SHA-256 `15868fdae93ad81648876ce96e36c739753444cdc9b3f80f8b0bf2808b60436c`. The binary hash records the E118-built executable used for E119; source edits after that readback are separate.

## Result and limits

This is one successful current live Calculator readback. It supersedes E113's earlier unable-to-read snapshot only for this current window state. The visual capture and UIA read both agree on `102`, but this is not an action or transition benchmark and the screenshot itself was not retained. The historical E107 task reports `action_control: unbound`; E121 later identifies `clearButton` in a separate catalog. `action_route_enabled` remains `false`, and `executed_actions` is `0`. The readback contains current PIDs but no process creation identity, run/reset generation, or sequence token; it cannot authorize a later action.

See [E120](../../../docs/research/2026-12-22-orbit-e120-precondition-token-policy/README.md) for the synthetic one-use token policy and its current evidence-provider gaps. Next step: obtain an independently trusted action-control mapping and task/run/reset/process-instance-bound evidence. Keep the native input route closed until the precondition and post-action verifier can use fresh, same-target evidence.
