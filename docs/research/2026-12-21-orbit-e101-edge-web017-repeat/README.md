# E101 preregistration for an Edge WEB-017 observation

**Scored run failed its exact-format acceptance.** Can the current Orbit build reproduce the [E079 observation](../../../experiments/rustfall/experiment-079-2026-12-21-orbit-edge-web017-observation/README.md) in a fresh Edge instance? This is within the previously authorized real-app observation benchmark. It permits one local inference and no UI input, paid API, subscription route, or cloud fallback.

## Gates before a scored run

1. Use the already authorized read-only task scope for one local inference. Verify local Orbit and Amp binaries, Edge and loopback Ollama, exact served model `qwen3.5:4b`, context 2,048 and low effort. Record versions, binary hashes, model digest and `/api/ps` snapshots at preflight, immediately before dispatch, and after dispatch. Require local loopback execution with no paid API, subscription or cloud fallback. If the exact local route is unavailable, stop before dispatch. Energy cost remains unknown unless measured.
2. Use task ID `obs-e101-web017-01`, a new run ID and evidence directory. Pin the E079 generated HTML SHA-256 `FC1F4CF0C9EF28F14D6B3F67045FA0DA227DA6A4AE0D503CC7FE5611D83BA21C`, E101 `active-task.json` SHA-256 `9F89B64455B2F074268A64D92F2348BCDC2AE7F7C2EF3F7FBF4B9EC9CE205BB9`, and E101 `oracle.json` SHA-256 `2D6384D6D4BE68D2C47E1B1F42A561630BFE99E1168D5BCF6C21EE429F4DB107`. Preserve the E079 protocol (`../../../experiments/rustfall/experiment-079-2026-12-21-orbit-edge-web017-observation/frozen-protocol.json`) unchanged and use a new runner with current binary pins. Serve only on an ephemeral 127.0.0.1 port; expose no mutation endpoints. Block nonloopback page requests before navigation, record blocked startup traffic separately, and fail on any unexpected fixture-origin request.
3. Require a fresh disposable Edge profile and exactly one visible, nonminimized target window belonging to its launched root PID. Launch with `--edge-skip-compat-layer-relaunch`. Record process creation time, profile identity, HWND and client geometry. Recheck the binding before capture. Never select an existing user window or capture the full desktop.
4. Independently read the rendered DOM with Playwright and the server event log. Require case `WEB-017`, status `Pending` and zero events. Before dispatch, capture the same window twice and require matching full-frame PNG hashes, recorded dimensions and visible-target DOM bounds. Require exact unchanged DOM and zero events across capture. Stop if either oracle or window binding is unavailable or ambiguous.

## One scored observation

The separate E101 runner (`run_e101.py`) and frozen protocol (`frozen-protocol.json`)
are present. The runner hash and current Orbit/Amp/Edge binary pins matched the
protocol, and `python -B run_e101.py --help` passed. A no-dispatch preflight
passed in `runs/preflight-20261222T005555Z-25092531/manifest.json`: two matching
1460×1029 same-window captures (SHA-256
`92adce62cb4990e8fccfec37afae84853b2ce61ec117a1838b6562b67482d59f`), unchanged
WEB-017/Pending DOM, zero fixture events, zero provider dispatches, verified
Edge exit/profile deletion, and stopped fixture server. No model inference
occurred. The 60-second timeout/late-result path was not exercised; the scored
attempt returned before the deadline.

## Scored result

The one-shot scored launch is preserved in
`runs/score-20261222T005735Z-147f0d45/`. It made one completed local Ollama
dispatch. Orbit returned `WEB-017 / PENDING`, which fails the frozen exact
response `WEB-017 / Pending`; capitalization is not normalized. The receipt
used `qwen3.5:4b` at context 2,048 and low effort, with 8,602 ms receipt
latency and 10,235 ms watcher elapsed time. It proposed and executed zero
actions, reported zero dispatch errors and no queue loss, and the saved provider
input hash matched both stable capture-only frames. Edge exit, isolated profile
deletion and fixture server shutdown were verified: the manifest shows no
remaining captured Edge/Orbit processes, no matching profile tokens, no
snapshot errors, and independent checks confirmed the disposable profile path
is absent. The runner did not preserve the return value from its optional
process-tree termination call, so final exit is verified but whether forced
termination was used cannot be independently audited.

The runner stopped on the exact-format mismatch before its final independent
DOM readback, so full task acceptance and end-state verification remain
unverified. The one-shot `.spent` marker exists. No retry was made or is
allowed for this E101 launch. Treat this as an exact-format failure, not a
semantic pass or action/verification result. The prompt showed uppercase
`STATUS` as a placeholder while the visible value was titlecase `Pending`;
that wording may help explain the output case, but it does not change the
frozen exact-string score.

Start a monotonic timer immediately before launching Orbit. Use `amp-watch-window` with Windows Graphics Capture for the selected HWND, one frame, one dispatch, 250 ms interval, pixel threshold 24, change threshold 0.02% and drop-new queue policy. Use local Ollama through Amp with 2,048 context tokens, low effort, 600 prompt tokens and the E079 prompt unchanged. Keep the supported 60-second dispatch timeout and enforce a 60-second parent wall deadline through final readback. A dispatch that consumes the full timeout leaves no time for successful final verification. On deadline, preserve partial evidence and mark the outcome unknown; do not claim server-side cancellation or retry.

> Observe case WEB-017. Return only the exact visible case ID and status in the form WEB-017 / STATUS. Do not click or propose actions.

Pass only if all checks hold.

- Frame 1 yields exactly one completed Ollama receipt and dispatch event associated with the watcher record, requested model and context. The exact response is `WEB-017 / Pending`. No queue loss, dropped/coalesced/undispatched frame indices, dispatch errors, proposed actions or executed actions occur. Stdout and persisted events agree.
- The saved provider input is readable and nonblank, and its full-frame PNG hash matches the stable two-capture preflight hash. Record frame dimensions and viewport target-text bounds.
- The independent final DOM and event readback matches the initial values within 60 seconds of timer start. Record elapsed time separately from receipt latency. A result that exceeds the wall deadline fails, even if its receipt later arrives.
- Cleanup succeeds. Verify each run-owned process by PID and creation time before stopping its tree. Confirm descendants and profile users are gone before removing only the disposable profile. Verify profile removal and server shutdown.

Stop on any failed check or timeout. Preserve partial evidence and report the failed gate. Never retry a dispatched or uncertain request. If ownership is unclear, leave the resource untouched and report cleanup as unverified.

This single repeated observation can establish only the result for this fixture and build. It cannot establish native action safety, general reliability, comparator parity, stable speed, billing savings or changes outside the monitored page.

The [E102 offline audit](../../../experiments/rustfall/experiment-102-2026-12-22-e101-web017-failure-audit/README.md)
pins and rechecks the scored failure without calling the provider or UI.
