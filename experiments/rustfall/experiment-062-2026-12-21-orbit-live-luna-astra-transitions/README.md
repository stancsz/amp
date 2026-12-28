# Experiment 062: live Luna/Astra transitions through Orbit and Amp Up

## Question

Can the current Rust Orbit watcher observe a live target-window status change, gate duplicate frames, and return a verified observation through Amp's Luna and Astra Codex routes?

## Frozen protocol

See frozen-protocol.json (`frozen-protocol.json`). Two new local synthetic application UIs were used: Northstar Support Desk (case CS-9127) and Aster Project Board (task AST-317). Each began in a known status and changed once after the target-HWND watcher started. Four fresh isolated Chrome windows were used in the crossed order Support/Luna, Project/Astra, Support/Astra, Project/Luna.

Rust sampled each target window 20 times at 250 ms with the unchanged 24-pixel / 0.02% gate and `drop-new` queue. The capture-only preflight sampled each UI eight times, triggered at frames 1 and 3, and dispatched zero provider requests. During live runs, Rust locally validated every request and exact captured PNG through Amp before a one-shot Codex dispatch. The child environment removed API-key and custom-endpoint variables. No mouse or keyboard action was enabled.

All four model sessions captured the same per-family initial and changed PNG bytes: 1460×1029 source images, prepared by Amp as 1280×902 attachments. Every run triggered frames 1 and 3, dispatched two calls, and reported no dropped or coalesced triggers.

## Results

All eight receipt-backed observations reported the correct case/task ID and visible status. There were zero proposed or executed actions. Each request had a unique RunId and one receipt.

| Family and model | Two-state rubric | Watcher elapsed for both states | Receipt latency range |
|---|---:|---:|---:|
| Support / Luna | 2/2 | 6.599 s | 1.520–1.728 s |
| Project / Luna | 2/2 | 6.594 s | 1.597–1.903 s |
| Support / Astra | 2/2 | 9.192 s | 3.394–4.811 s |
| Project / Astra | 2/2 | 10.106 s | 4.605–4.959 s |

Across four calls per model, Luna receipt latency had a 1.663 s median (1.520–1.903 s); first text had a 1.086 s median (1.006–1.218 s). Astra receipt latency had a 4.708 s median (3.394–4.959 s); first text had a 3.661 s median (2.458–4.312 s). These are four observations per model, not stable latency distributions.

For the changed-state requests, capture-to-completed-event time was 1.365 s and 1.612 s for Luna, and 8.155 s and 7.397 s for Astra. These include the time waiting behind the initial request: the changed-frame queue waits were 1.154–1.324 s for Luna and 2.747–3.846 s for Astra. The complete two-state watcher sessions took about 6.6 s for Luna and 9.2–10.1 s for Astra.

From watcher start through the final state response, the two complete workflows had median latency 3.811 s for Luna (3.687–3.934 s) and 9.648 s for Astra (9.191–10.105 s). Their reciprocals are 15.7 and 6.2 completed workflows per minute at this small n=2; this is a latency-based throughput equivalent, not a load test.

| Model | Calls | Input / cached / output tokens | Estimated Standard credits | API-list equivalent, not billed | Confirmed USD / subscription units |
|---|---:|---:|---:|---:|---|
| Luna | 4 | 6,432 / 0 / 129 | 0.0176925 | $0.0007077 | Not returned |
| Astra | 4 | 6,432 / 0 / 218 | 1.5044 | $0.060176 | Not returned |

At the frozen published rates, Luna's API-list equivalent is 98.82% lower for these exact observations, with identical input-token totals. The Codex receipts returned no confirmed USD or subscription units, so neither API-list equivalent is observed billing.

Both workflows completed for each model, using two calls per workflow. The API-list equivalent per completed two-state synthetic workflow is $0.00035385 for Luna and $0.030088 for Astra; the corresponding credit estimates are 0.00884625 and 0.7522. Freefall's pinned fixture estimate is $0.00137577 per success, so the Luna rate-equivalent is 74.3% lower on these different synthetic tasks, while Astra is 21.9× higher. This is a cross-fixture comparison of model-rate estimates: the Orbit receipts were on a Codex subscription and returned no billed USD or subscription units, so the result does not establish cash savings or workload parity. See the preserved Freefall cost denominator (`../experiment-053-2026-12-20-orbit-rust-luna-api-provider/cost-sensitivity.json`).

Across 80 sampled frames, the gate sent eight requests (two per 20-frame session). This is 90% fewer than a one-request-per-sample counterfactual; no live always-dispatch arm was run. Experiment061 remains the paired gated/always saved-frame comparison.

## Execution note

The first harness attempt completed Support/Luna, Project/Astra, and Support/Astra, then Python 3.14 raised a temporary Chrome-profile cleanup error after the Support/Astra Rust summary was written. The saved Rust events, summaries, eight per-call markers, and receipts were audited. The Python manifest for that terminal session was reconstructed from those artifacts; the session was not rerun. After the cleanup handling was fixed, the resume path skipped all three existing sessions and ran only Project/Luna.

## Limits and next work

The two synthetic UI families each contain one transition and two related states. This validates the live Rust/Amp plumbing and gives an early speed/cost signal, but it does not establish real-app accuracy, stable model rankings, actual subscription spend, whole-PC energy, or Skydive/Freefall parity. The next experiment should use more independent task cases across several UI families and measure verified completion rate, trigger loss under longer runs, full task latency, actual available billing, and valid whole-route energy. Keep actions disabled.

## Audit and run

`audit_experiment.py` checks the capture-only preflight, source and image hashes, exact one-shot request/validation/response/receipt fields, served models, task rubrics, queue counters, action counts, usage, rate calculations, and latency derivations without contacting a provider.

    python experiments/rustfall/experiment-062-2026-12-21-orbit-live-luna-astra-transitions/run_experiment.py preflight
    python experiments/rustfall/experiment-062-2026-12-21-orbit-live-luna-astra-transitions/run_experiment.py dispatch
    python experiments/rustfall/experiment-062-2026-12-21-orbit-live-luna-astra-transitions/audit_experiment.py

The audit command is read-only. The preflight and dispatch commands refuse to overwrite existing run artifacts; run a new dated experiment for another live sample. Never retry an uncertain one-shot RunId or marker.
