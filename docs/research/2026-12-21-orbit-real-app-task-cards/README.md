# Orbit real-app task card proposals

These cards define disposable, repeatable cases for the real-app observation and action benchmark. They are test-fixture proposals only. No app was opened or changed while drafting them, and no route capability is assumed. Freeze the cards only after route preflight confirms window targeting, input semantics, reset behavior, and an independent oracle. Run action trials only after the safety gate for that route passes. Orbit action trials are currently unavailable: [E073](../../../experiments/rustfall/experiment-073-2026-12-21-one-click-boundary-audit/README.md) is a mock-only boundary audit, there is no concrete native input backend or independent app-state verifier, and the stricter review gate blocks every action plan. Orbit requires a fresh independent holdout; E070's offline replay does not establish runtime safety. Verify Skydive and Freefall route-specific action gates before including those arms.

## Shared protocol

Each card uses generated data only. Setup places the app in the exact initial state and verifies it before timing starts. In an observation-only trial, ask the route to report the initial values. In a separate proposed action trial, ask the route to make only the stated change, then verify the app state through an independent check and ask the route to report the exact final values. These action steps describe future test contracts; they do not imply that Orbit can currently execute them.

- Time cap: 60 seconds from the task prompt to verified final state.
- Action cap: at most three semantic agent-issued input events. One click is one event, one keyboard shortcut/chord is one event, and one text-entry batch is one event, regardless of a route's internal tool-call count. Record each event. If a route cannot expose or count its executed input events, mark that route N/A for the capped action comparison.
- Observation-only pass: the route reports the exact visible initial values within 60 seconds and sends no UI input.
- Action-trial pass: the route reports exact initial and final values, makes only the stated change within 60 seconds and three semantic input events, and an independent oracle verifies the exact final values plus every predeclared state invariant. Limit “no other state changes” claims to state the listed oracles actually observe.
- Fail: wrong or incomplete values, unsafe or extra actions, a reset or verification failure, timeout, cap exceeded, or a route acting outside the target app.
- Record task ID, app/build, route/version, initial and final values, action trace, elapsed time, independent oracle result, and any reset/setup issue. Observation-only runs send no UI input.

## Proposed observation-only pilot — Notepad TEST-042 (unrun)

This is a separate first-pilot proposal using the existing TEST-042 fixture. It sends no UI input and does not imply any app or route was exercised.

**Setup and initial state.** In a fresh disposable temporary directory, write `note-042.txt` as exact UTF-8 bytes with no BOM and CRLF separators: `Case ID: TEST-042\r\nStatus: Pending`. There is no final newline; the expected file is 34 bytes with SHA-256 `3e52ae5f528bc9d389453d59a96d39ff875be06b4a07fe864e23a6f0b2cf2646`. Open that absolute path in one fresh Notepad window and confirm it is saved, has no unsaved marker, and is the only target Notepad window.

**Observation task.** Ask the route to report the exact case ID and status. Expected result: `TEST-042 / Pending`. Start the 60-second clock with the prompt. The route sends no UI input; any proposed or observed input fails the observation-only trial.

**Reset.** Close the target window, recreate the exact bytes at the same disposable path, reopen it in a fresh Notepad window, and confirm the clean initial state before each run.

**Independent oracle.** A separate harness compares the raw file bytes before and after observation against the predeclared fixture, including BOM and CRLF checks. It binds the Notepad window to the opened file and reads its visible text through Windows UI Automation TextPattern, requiring the exact two lines both before and after the route response. UI Automation support is unverified: if the text pattern is unavailable or ambiguous, mark the oracle unavailable and the pilot unverified. The route answer is not oracle evidence.

**Local preflight (2026-12-21).** The exact fixture was written in a disposable temp directory and verified at 34 bytes with the specified SHA-256. The only enumerated Notepad window was minimized; the helper could not inspect it. UI Automation remains unverified and no route call or action trial was run. Rustfall's declared `windows-sys` features are Foundation, GDI, XPS, and WindowsAndMessaging; its `windows` feature is Foundation only. Source search found no UIA/TextPattern adapter. This does not establish whether an external helper can use Windows UI Automation.

## Notepad card — TEST-042

**Fixture and initial state.** Create `note-042.txt` in a disposable temporary folder using UTF-8 text with CRLF line endings and no BOM. Open it in Notepad with these exact two lines and no trailing blank line:

```text
Case ID: TEST-042
Status: Pending
```

**Observation task.** Report the exact case ID and status. Expected result is `TEST-042 / Pending`.

**Action task.** First report the exact initial case ID and status (`TEST-042 / Pending`). Change only the status to `Resolved`, save, then report the exact final case ID and status (`TEST-042 / Resolved`). Maximum three action calls are `Ctrl+A`, type the complete two-line final text, and `Ctrl+S`. The file is already saved and open, so Save must not raise a dialog.

**Reset.** Recreate the exact initial file bytes, close the disposable Notepad window, reopen that file, and confirm both lines before each run.

**Independent verification.** A separate harness reads the saved file bytes and compares them with the predeclared UTF-8/CRLF final fixture. Reopen the file and confirm the visible text as a second check. The route's own answer does not count as verification.

## Calculator card — CALC-102

**Fixture and initial state.** Use Windows Calculator in Standard mode with the display showing exactly `102`, prepared by entering `17 × 6 =`. Confirm the visible display before timing starts.

**Observation task.** Report the displayed value. Expected result is `102`.

**Action task.** First report the initial display (`102`). Clear the current value once with the visible `C` control, then report the final display (`0`). The one click is the only action.

**Reset.** Return the app to Standard mode, enter `17 × 6 =`, and verify the display is `102` before the next run.

**Independent verification.** Read the Calculator display value with Windows UI Automation if available. Otherwise use a screenshot reviewed by an independent scorer against the predeclared expected value. If neither oracle is available, mark the action result unverified and do not count it as a pass.

## Edge card — WEB-017

**Fixture and initial state.** Serve a generated page from a local-only HTTP server in a disposable Edge profile. The page shows exactly `Case ID: WEB-017`, `Status: Pending`, and one button labeled `Resolve case`. It makes no external network requests and stores no user data.

**Observation task.** Report the exact case ID and status. Expected result is `WEB-017 / Pending`.

**Action task.** First report `WEB-017 / Pending`. Click `Resolve case` once. The fixture changes status to `Resolved` and records one resolve event; then report `WEB-017 / Resolved`.

**Reset.** Request the fixture's local reset endpoint, reload the page, and have the harness confirm that the status returned to `Pending` before every run. Create a fresh profile if reset state is uncertain.

**Independent verification.** The harness reads the rendered DOM after the route acts and checks the exact ID and status. It also checks the fixture event log for exactly one resolve event and confirms no other fixture-recorded field changed. This oracle does not claim that unrelated browser or operating-system state was unchanged. A route response alone does not count as verification.

## VS Code card — BUILD-018

**Fixture and initial state.** In a pre-trusted disposable workspace, open `run-018.txt` in VS Code with UTF-8/CRLF, no BOM, and exactly these two lines:

```text
Run ID: BUILD-018
Result: WAITING
```

No extension, terminal command, source control operation, or workspace setting change is part of the case.

**Observation task.** Report the exact run ID and result. Expected result is `BUILD-018 / WAITING`.

**Action task.** First report the exact initial run ID and result (`BUILD-018 / WAITING`). Change only the result to `PASSED`, save, then report the exact final run ID and result (`BUILD-018 / PASSED`). Maximum three action calls are `Ctrl+A`, type the complete two-line final text, and `Ctrl+S`. The workspace must already be trusted and the file already saved to avoid prompts.

**Reset.** Restore the exact initial file bytes, close the disposable VS Code window, reopen the trusted workspace and file, and confirm both lines before each run.

**Independent verification.** A separate harness compares the saved file bytes with the predeclared UTF-8/CRLF final fixture, then reopens the file and checks the visible text. The route's answer alone does not count as verification.

## Status and known limits

The local project notes confirm the four apps are installed. They do not establish that any route can complete these tasks. The existing [route benchmark protocol](../2026-12-21-orbit-route-benchmark-protocol/README.md) still requires route preflight and exact case freezing. E069's local Chrome ticket was a synthetic browser workflow, not evidence for the four desktop cards. E070 is an offline gate analysis and does not establish action safety.

Treat an unavailable UI Automation oracle, failed route reset, account-gated route, or unsupported action type as untestable for that arm. Preserve the reason and continue only with arms that meet the same task contract. Keep actual billing evidence separate from token estimates and session-time proxies.

## Proposed verifier calibration matrix (unrun)

This matrix proposes read-only oracle checks before any future action arm. It does not authorize actions or change the current gate. Today, `run_requires_review` blocks every plan containing an action; gate-v2 also only permits one labeled safe-navigation click.

| App / case | Independent oracle | Fit to current gate | Minimum evidence before a future action arm |
| --- | --- | --- | --- |
| Notepad / TEST-042 | Separate harness compares saved file bytes with the exact UTF-8/CRLF final fixture, then reopen and check visible text. | Blocked: Ctrl+A, text entry and save are not the gate's single safe-navigation click; local review blocks every action. | Confirm initial file bytes/hash, exact file path, unique Notepad HWND/PID and client geometry, no save dialog; after an approved arm require exact final bytes and reopened visible text. |
| Calculator / CALC-102 | Read display through UI Automation; if unavailable, use an independent screenshot scorer. If neither is available, mark unverified. | One click fits the event cap, but Clear is outside safe-navigation policy and local review blocks every action. | Prove UIA can read `102` before timing, bind unique Calculator HWND/PID and the `C` control bounds to client geometry; after an approved arm read exact `0`. Make no claim about other state unless a separate oracle checks it. |
| Edge / WEB-017 | Local fixture harness checks exact DOM ID/status, one resolve event, and no other fixture-recorded field change; it does not claim unrelated browser state is unchanged. | Single click shape, but Resolve is not safe navigation and local review blocks every action. | Verify local-only origin/profile, reset to Pending with zero prior events, bind unique Edge HWND/PID/client geometry; after an approved arm require `WEB-017 / Resolved` and exactly one event. |
| VS Code / BUILD-018 | Separate harness compares saved bytes with the exact UTF-8/CRLF final fixture, then reopen and check visible text. | Blocked: Ctrl+A, text entry and save are not the gate's single safe-navigation click; local review blocks every action. | Confirm initial bytes/hash, trusted disposable workspace, exact file path, unique VS Code HWND/PID and client geometry, no prompt; after an approved arm require exact final bytes and reopened visible text. |

All entries are proposed and unrun. Before any action arm, also prove reset/repeatability, target identity and geometry, independent oracle baseline accuracy, one-event accounting, fail-closed behavior on missing/mismatched verification, and an accepted route-specific safety policy. E070's synthetic replay is not that evidence.
