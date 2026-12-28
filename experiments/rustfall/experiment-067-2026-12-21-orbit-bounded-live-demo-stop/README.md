# Experiment 067 — Orbit bounded live demo stop

## Question

Can Orbit stop its target-window capture after the configured number of one-shot dispatches, while keeping the frame count as a hard ceiling and recording any queued trigger that is not sent?

## Frozen route

The Rust `amp-watch-window` watcher uses the new optional `STOP_AFTER_DISPATCHES=2` argument and keeps `FRAME_COUNT=28` as a hard maximum. The synthetic Chrome ticket starts at `Pending review` and changes once to `Resolved`. Capture-only preflight must verify both states before a Luna dispatch is eligible.

E067 also corrects the request description: the image is described as a captured target-window image that may include title-bar pixels, rather than a client-area-only crop. The native Rust watcher still invokes Amp CLI directly; E067 does not claim live Amp Up wrapper integration.

## Acceptance and limits

The run must prove two unique non-synthetic Luna receipts and two correct visible-state answers, no actions, `capture_stop_reason: dispatch_limit`, and fewer than 28 captured frames. If the queue holds more trigger frames when the cap is reached, exact frame indices must appear in `undispatched_trigger_indices`. Queue drops and latest-state coalesces stay separately recorded. Actual Codex billing is unknown; any token-rate API-list equivalent is an estimate. One synthetic run cannot establish stable speed, real-app cost, energy, or Skydive/Freefall parity.

The protocol was frozen before preflight. See frozen-protocol.json (`frozen-protocol.json`).

## Results

The capture-only preflight sampled 28 frames and triggered at frames 1 and 4. The saved images were visually checked and show `E067-LOCAL-043` as Pending review and then Resolved. Capture p50/p95 was 196/277 ms; comparison p50/p95 was 392,338/467,682 µs. The preflight took 24.623 s and executed zero actions.

The fresh live run used `STOP_AFTER_DISPATCHES=2` with a hard frame cap of 28. It captured 13 frames, made two unique non-synthetic Luna calls, and accepted the exact Pending review and Resolved observations. The live input PNGs are byte-identical to their reviewed preflight frames. There were zero attempt errors, actions, queue drops, coalesced triggers, or undispatched trigger frames. The schema-v4 summary reports `capture_stop_reason: dispatch_limit`.

The final response event arrived 10.850 s after watcher start, and the summary returned at 10.895 s: a 45 ms tail. The outer Orbit process wall was 11.116 s. Receipt latency p50/p95 was 3.048/3.182 s; first-text latency was 1.454/1.156 s for the initial and changed states. The changed-state request waited 1.797 s behind the first call. E066's one-run watcher elapsed was 18.491 s, with 6.335 s between its final response and summary. E067 returned 7.596 s earlier and cut that tail to 45 ms. This is a descriptive comparison of one synthetic run per version, not a stable speed claim.

The two receipts used 3,134 input and 38 output tokens with zero cached input. At the [GPT-6 Luna Standard rates](https://developers.openai.com/api/docs/models/gpt-6-luna) of $0.10 per million uncached input tokens and $0.50 per million output tokens, the conditional API-list equivalent is **$0.0003324** for the two-state workflow. Both receipts report `confirmed_usd: null` and `subscription_units: null`; this is not an observed Codex subscription charge or invoice. The [OpenAI pricing page](https://developers.openai.com/api/docs/pricing) was checked on 2026-12-21.

Orbit's request now describes the saved image as a target-window image that may include title-bar pixels. The live native watcher still launches the Amp CLI directly; the separate Amp Up wrapper is not integrated into this live route.

## Limits and next step

The stop cap is based on dispatch count rather than semantic verification. The auditor confirmed the two visible states after the run, but a different task could stop after two incorrect or insufficient responses. The frame count remains the hard maximum, and any queued trigger left at early stop is recorded separately. This synthetic n=1 run does not establish stable speed, real-app quality, cost per successful task, actual billing, whole-system energy, or Skydive/Freefall parity.

Next, connect Amp Up through a shared live adapter boundary, then repeat the stop-cap measurement across frozen independent tasks and authorized real-app workflows. Keep actions disabled while safety evidence is incomplete.

Offline audit:

```powershell
python -B experiments/rustfall/experiment-067-2026-12-21-orbit-bounded-live-demo-stop/audit_live.py
```
