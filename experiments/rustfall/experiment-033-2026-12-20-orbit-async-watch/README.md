# Experiment033: Orbit watch capture stays live during inference

> **Archive note.** The preflight readings remain in the local Experiment 032 run directory.

Date: 2026-12-20

## Change

Reworked `observe-watch` so a dedicated capture/gate thread samples at the configured interval while the main thread handles one local Ollama request at a time. The producer retains only a bounded two-frame queue; unchanged frames are not queued. If changed frames arrive faster than requests complete, new trigger frames are dropped instead of growing memory without bound. Each model event records how many trigger frames were dropped before it, and a final JSON summary reports frames captured, gate triggers, model dispatches, dropped triggers, elapsed time and zero executed actions. No screenshots are saved.

This removes model latency from the sampling schedule, but it does not guarantee detection of transitions shorter than the sampling interval. Queue pressure is visible as dropped triggers and must count against evaluation quality.

## Verification

- Rustfall formatting and offline Clippy passed.
- Rustfall tests passed 36/36, including a deterministic bounded-queue/drop-counter test.
- The E032 30-sample GPU preflight was retried with unique output paths and refused: utilization ranged 40–48% (maximum48%); inference did not start. Raw readings are preserved at guard-001.json (`../experiment-032-2026-12-20-orbit-change-gated-watch/runs/guard-001.json`).
- No live screen was captured and no model request was made.

## Limits and next work

The code path has not been exercised against a controlled running application. Queue drops, transition recall, model quality, end-to-end response speed, provider cost and energy savings are unknown. Next use an isolated app with annotated transitions and an always-dispatch baseline. Keep actions disabled and run local inference only after a fresh sustained idle preflight passes.
