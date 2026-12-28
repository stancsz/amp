# E121: Calculator Clear control discovery

## Goal

Recheck the CALC-102 task card's Clear action control through a bounded, read-only UIA scan of the currently selected Calculator window, then pin a separate action contract without changing the UI.

## Method and result

Orbit's new `uia-controls HWND HWND_PID ELEMENT_PID MAX_CONTROLS` command inspects descendants of the selected app window and filters results to the app PID. It emits AutomationId, accessible name, type, enabled/offscreen state and Invoke-pattern availability; it never calls Invoke. The implementation first materializes the full UIA descendant collection, then rejects counts above 4096 and caps emitted app-owned rows at `MAX_CONTROLS` (1–512). This is a post-enumeration count check, not a traversal-time or allocation bound; string lengths and total JSON bytes are also uncapped. Accessible names can themselves contain displayed text (including `Display is 102`); the command does not read ValuePattern/TextPattern values or capture screenshots.

Two captured scans of HWND `14031088`, owner PID `27900`, and Calculator element PID `67664` each report 46 app-owned controls. Both reports identify exactly one `clearButton` named `Clear` and one distinct `clearEntryButton` named `Clear entry`. `clearButton` was reported as an enabled Button (`control_type: 50000`) with UIA Invoke available. The two Clear summaries match. The evidence bundle also contains `Display is 102` task-readback reports. Those JSON files have no timestamps or command receipts, so the bundle alone does not prove that the readbacks occurred before and after the scans. The inspector checks `IsWindowVisible`, but does not reject a minimized window. Evidence files and their checksums are listed in `control-evidence.json` (`control-evidence.json`).

The new source-pinned task catalog (`task-ui-contracts.json`) binds CALC-102's `CalculatorResults` Name readback and the distinct `clearButton` UIA Invoke control to the task card's one-event `Display is 102` → `Display is 0` transition. The postcondition is the task card's expected value, not an observed result.

## Limits

No control was invoked, no model inference ran, and `executed_actions` remains `0`. `action_route_enabled` remains `false`. This is a live control identity/capability report, not an action-success or postcondition result. It does not prove process creation identity, task/run/reset provenance, or attach a live monotonic token to the scans. The current E120 token has only a synthetic test issuer. Keep native input disabled until current evidence providers, a traversal-time bounded targeted inspector, timestamped capture receipts, minimized-window rejection, and an independent post-action `Display is 0` readback are wired through the boundary.

E113's prior UIA enumeration failed to find CalculatorResults or Clear. E121 supersedes that result only for this later current window/session. E107 remains the historical readback-only catalog with an unbound action control; this separate catalog is pinned from the two E121 scans.

## Verification

- `task-contract-audit` reports `bindings_complete: true`, `action_control: bound`, and `action_route_enabled: false` for `calc102-clear-display`.
- Pinned catalog resolution matches the exact readback candidate and `clearButton`/`uia_invoke`; `clearEntryButton` does not match.
- `task-verify ... calc102-clear-display` reads `Display is 102`, reports the catalog binding as present, and records zero executed actions.
- Rustfall Windows MSVC format, Clippy, 147 tests and build passed on Rust 1.95 using offline dependencies.

Run binary SHA-256: `285ec5763a2b82adc08e59296af8b440637b2326c0153e9a60134b5d146d049d`. Catalog SHA-256: `f89b760aafe4c61b528806dbeae777f27e48aa0c3515f70257473ded8a62d3ab`. The catalog's evidence-manifest SHA-256 is `908e11c1410e00a8fe1521b0a843bb7f54deb703de11f4ed34a9901090ae6cfa`.
