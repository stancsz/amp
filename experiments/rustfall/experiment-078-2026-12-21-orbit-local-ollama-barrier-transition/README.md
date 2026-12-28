# Experiment078: barrier-synchronized Orbit live transition

Status: one scored attempt completed with a runner-side file-read race; an independent offline postcheck verified the observation acceptance. This experiment targets the E077 frame-mapping failure by pausing the debug Orbit capture loop after frame 2, when the synthetic Support Desk remains OPEN. The harness confirms frame 2 did not trigger, independently reads OPEN from the fixture DOM, changes the status to RESOLVED, waits two animation frames, confirms RESOLVED, and releases Orbit to capture frame 3.

The barrier is opt-in and debug-build-only. Its run prefix must match `ORBIT_AMP_RUN_PREFIX`; the release token must match that prefix and frame. A frame-2 trigger, marker collision, invalid token, or five-second timeout fails closed. With no opt-in variables, normal watcher behavior has no barrier wait.

The frozen case is `obs-e078-01` / CS-9473. The runner requires the pinned Amp and Orbit hashes, calibrated same-window OPEN and RESOLVED captures, an unloaded local `qwen3.5:4b` model, and the explicit `--benchmark-cold-start` flag for the one scored local Ollama task. The task is observation-only and expects exactly two calls on frames 1 and 3, zero proposed or executed actions, and no queue loss. A failed or uncertain run is retained and never retried under the same output directory or run prefix.

This single synthetic transition is a compatibility smoke. It does not establish independent application readback, native action execution, bounded autonomy, real-app parity, Skydive or Freefall parity, stable latency, confirmed billing, or energy use.

## Recorded observation

Run `e078-cs9473-6fc3fbc6` made two completed local Ollama calls on frames 1 and 3. The exact summaries were `CS-9473 / OPEN` and `CS-9473 / RESOLVED`; both saved inputs matched the calibrated ROI hash for their DOM-labeled states. Both receipts served `qwen3.5:4b` with context 2048, zero proposed or executed actions, and no queue loss. The watcher captured 8 frames, reported 2 dispatches, and completed in 11.401 seconds. Receipt latency was 6.922 seconds for the cold first call and 1.375 seconds for the second; these two observations are descriptive only.

The runner initially failed because it attempted to decode frame 3's `input.png` before Orbit finished writing it. The raw manifest remains failed and contains a stale top-level `provider_dispatches: 0`; the saved event log, stdout, summary, receipts, and now-complete PNGs provide the two-call evidence. `offline-postcheck.json` records the independent recheck, including event/stdout agreement, exact frame and summary checks, ROI hashes, zero actions, and verified process exit. The runner now waits through partial live PNG writes. No retry was made under the same run prefix.

Run a capture-only calibration with:

```powershell
python .\run_e078.py
```

Only the explicitly authorized scored mode dispatches to local Ollama:

```powershell
python .\run_e078.py --benchmark-cold-start
```
