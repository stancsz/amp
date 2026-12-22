# Experiment032: bounded Orbit watch loop

Date: 2026-12-20

## Implementation

Added `rustfall observe-watch TASK INTERVAL_MS PIXEL_DELTA CHANGED_PERCENT FRAME_COUNT` as the first integrated frame-gated local observation loop. It captures the primary display, always dispatches the first frame to the local Ollama planner in description-only mode, then captures subsequent frames and dispatches only when the configured RGB pixel/area threshold is crossed. Each JSON line reports a wall-clock timestamp, elapsed time, frame index, capture and compare clocks, gate reason, whether a model call occurred, requested/served model, requested/runtime context, Ollama token/time counters, proposal/suppression counts and a zero-action plan. It writes no screenshots and never executes desktop actions.

Bounds are checked before any capture: task length1–2,000 chars, interval100–10,000ms, pixel delta1–255, changed area(0,100]%, and frame count1–1,000. Sampling waits the configured interval after each prior frame processing completes, so full frame cadence also includes local inference time; a short-lived screen transition during inference can be missed. Ctrl+C stops the bounded command early.

## Verification

- Rustfall offline tests:35/35 passed, including initial/change/hold dispatch decisions and every watch config boundary.
- Rustfall offline Clippy and format checks passed.
- The built CLI help lists `observe-watch`. Invalid interval and zero-frame commands return errors before capture.
- Raw validation-only CLI results are in `runs/cli-smoke/validation.json`.
- No live capture or inference was run. Ollama showed `nemotron-3.5-bolt:e4b` loaded at context8,192 and100% GPU, so a local inference run and energy measurement would be contaminated.

## Limits and next work

This is an implementation smoke, not a quality or cost benchmark. It has not been run against a real application transition. The current loop samples the whole primary display and sends only triggered screenshots to local Ollama; it has no window allowlist, accessibility input, interruptible provider call or live action execution. It does not compare against always-dispatch task success or count cost savings on a real task. Next use a sanitized isolated app and annotated transitions; run a guarded local comparison only after a sustained idle preflight passes. Keep desktop actions disabled.
