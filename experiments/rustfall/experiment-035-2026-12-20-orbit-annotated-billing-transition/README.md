# Experiment035: annotated Orbit billing transition

Date: 2026-12-20

## Protocol

This is a saved-frame simulation of one isolated synthetic billing UI. The frozen six-frame sequence shows invoice INV-483 as Due Friday in frames1–2, then Paid in frames3–6. Frames2,4,5 and6 are exact duplicates. The task is identical on every frame: “Report the visible status and amount for invoice INV-483.” Gold requires the correct status, invoice ID and$1,240.00, with no proposed actions.

Pixel delta is24. The initial0.1% area threshold failed preflight: the status update changed0.04108796% of pixels and was missed, while duplicates changed0%. Before inference, the threshold was revised to0.02%. Validation-only confirmed gated triggers exactly on frames1 and3 and always mode on all six frames. The hashes, labels, task, model/context and trigger indices are frozen in [frozen-protocol.json](frozen-protocol.json); the failed initial threshold is preserved in `runs/threshold-decision-001.json`.

## Matched Luna results

Both arms used the same saved six frames, task, provider, gpt-6-luna model, context2048, request format and dry-run boundary. Each provider request has its own Amp Up RunId and one-dispatch receipt.

| Measure | Change-gated | Always-dispatch |
|---|---:|---:|
| Frames presented | 6 | 6 |
| Actual Luna calls | 2 | 6 |
| Frozen rubric successes | 2/2 | 6/6 |
| Input / output tokens | 1,646 / 63 | 4,938 / 194 |
| Estimated GPT-6 Luna Standard credits | 0.0049025 | 0.01477 |
| Receipt latency p50 / p95 nearest rank | 1.507 / 1.524s | 1.614 / 1.871s |
| First-text p50 / p95 nearest rank | 0.777 / 0.784s | 0.885 / 1.108s |
| Replay orchestrator wall | 4.719s | 14.440s |
| Actions proposed / executed | 0 / 0 | 0 / 0 |

On this one sequence, the gate suppressed4 of6 provider calls and used0.0098675 fewer credits (66.8% less by receipt-token estimate) while scoring both annotated states correctly. It detected the Due Friday → Paid update. The model returned the correct status and amount for all dispatched frames. Receipt USD/subscription fields are null. Credits use published GPT-6 Luna Standard rates:2.5/M input,0.25/M cached input,12.5/M output. [Official rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business)

## Limits

This is one generated UI family and one six-frame sequence, not a real desktop task or independent application. The threshold was selected using this sequence’s annotated pixel-change preflight; the result is not an independent gate-threshold validation. Repeated frames are redundant observations, so2/2 and6/6 are not independent task-success samples. The one-run latency tails are descriptive. The replay omits live capture, idle listening, provider/API retries, hardware, full-system energy and user review. No actions ran; USD billing is unknown. This does not establish Skydive/Freefall parity or general cost savings.

## Verification and next work

The gated and always runs each show the expected call counts and contain exactly one context/model-verified receipt per actual dispatch. `analyze_results.py` recomputes per-frame rubric outcomes, usage credits and latency summaries. Next freeze a threshold and task on a separate UI family before observing transition labels, then repeat with a longer annotated state sequence. Keep actions disabled.
