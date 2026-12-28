# E122: Targeted bounded Calculator Clear inspection

## Goal

Replace broad `FindAll` discovery with an incremental read-only UIA walk for one catalog-selected control, reject minimized windows, and capture a sequenced readback/control/readback benchmark receipt.

## Implementation

The new Windows-only `uia-control HWND HWND_PID ELEMENT_PID AUTOMATION_ID MAX_NODES MAX_ELAPSED_MS` command uses the UIA raw-view tree walker. It advances one child or sibling at a time, reads names only for nodes matching the requested AutomationId, checks HWND visibility/minimized state and owner PID both before and after the walk, and rechecks the matched element's PID and AutomationId. Matching evidence includes type, enabled/offscreen state, Invoke-pattern availability, and screen-coordinate bounds. Output is capped at one unique match with a 512 UTF-16-unit Name limit. A node or elapsed-time limit fails with no JSON result, so truncated traversal cannot be mistaken for unique/absent evidence.

The elapsed budget is cooperative: Rust checks it between synchronous COM calls. One UIA provider call already in progress can exceed the budget; this command does not claim a hard process deadline or provider cancellation. The Windows UIA documentation says TreeWalker navigation can cross processes and the UIA tree may change while walking, so repeated matching scans are evidence for this observed session, not a guarantee of immutable UI state. [TreeWalker navigation](https://learn.microsoft.com/en-us/windows/desktop/api/UIAutomationClient/nn-uiautomationtreewalker), [GetNextSiblingElement semantics](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomationtreewalker-getnextsiblingelement).

## Current Calculator result

Orbit ran five read-only commands in one PowerShell process with wrapper UTC and `Stopwatch` receipts: pre-readback, targeted Clear scan, middle readback, targeted Clear scan, post-readback. All five commands completed in that order. Each readback verified `Display is 102`. Both scans completed full traversal after 88 nodes, in 69 ms and 70 ms, and found exactly one enabled, onscreen Button (`control_type: 50000`) named `Clear`, with Invoke available and bounds `[2186, 817, 2262, 864]`. The repeated control summaries match. The wrapper records every output hash and monotonic start/end ticks.

Negative checks with `MAX_NODES=10` and `MAX_ELAPSED_MS=1` both exited 2 with an incomplete-evidence error and no partial JSON. Neither scan invoked a control or sent input. Every result reports `action_route_enabled: false` and `executed_actions: 0`.

## Limits

E122 establishes a current, targeted control identity/capability preflight. It does not authenticate process creation/image identity, create trusted task/run/reset provenance, mint a production action token, invoke Clear, or observe `Display is 0`. The current E120 token remains test-issued only. Native execution and postcondition verification remain open.

The evidence manifest's `src/ui_verifier.rs` digest is the historical source pin used for E122. Later source changes added the separate process-instance stamp provider and related validation. A follow-up build also replaced `target/debug/orbit.exe`, so the original E122 binary is no longer retained at that path. The manifest preserves the original binary hash from the receipt and records the replacement binary hash and current source hash separately. Do not update either historical run hash to the current file hash.

## Artifacts

- `sequence-receipt.json` (`sequence-receipt.json`): ordered commands, UTC and monotonic timings, exit codes, complete outputs, output hashes, binary/catalog hashes.
- `validation.json` (`validation.json`): independently recomputed ordering, readback, unique-control, geometry, output-hash, and disabled-action checks.
- `budget-stop-checks.json` (`budget-stop-checks.json`): node and elapsed budget rejection results.
- `evidence-manifest.json` (`evidence-manifest.json`): SHA-256 hashes for source, binary, catalog, and E122 artifacts.

Windows MSVC Rust 1.95 checks: Rustfall fmt, Clippy (`-D warnings`), 152 tests, and build passed. Root fmt, Clippy, tests, archive verification, and `git diff --check` are recorded at delivery after the final docs pass.
