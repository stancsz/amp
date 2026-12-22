# Experiment041: Astra replay on the project tracker

This frozen replay uses Experiment040’s production Windows Graphics Capture frames from a separate synthetic project-tracker UI (AST-242). It compares the unchanged RGB app-surface gate against always-observe using the currently supported reviewed `gpt-6.3-astra` model, context 2048. Both arms use the same six-frame state sequence and no action execution.

## Frozen protocol

See [frozen-protocol.json](frozen-protocol.json). The gated arm dispatches only the initial frame and the In progress → Complete transition (frames 1 and 3); the always arm dispatches all six frames. All eight exact packets and attachments must pass Amp review validation before the first provider call. One-shot markers and receipts are preserved; a failed dispatch is never retried under the same run ID.

## Result

All eight exact reviewed packets passed validation before dispatch. The gated arm called Astra for frames 1 and 3 and passed 2/2 rubric checks. The always arm called for all six frames and passed 6/6. Every response identified AST-242 and the visible status; no action was proposed or executed.

| Measure | Gated | Always |
|---|---:|---:|
| Model calls | 2 | 6 |
| Input / output tokens | 3,052 / 56 | 9,156 / 168 |
| Estimated Standard credits | 0.6664 | 1.9992 |
| Hypothetical API Standard list-price equivalent | $0.026656 | $0.079968 |
| Orchestrator wall time | 7.068 s | 22.771 s |
| Receipt latency p50 | 3.470 s | 3.692 s |
| First text p50 | 1.869 s | 2.073 s |

The gate cut calls and estimated credits by 66.7% in this one six-frame sequence. The 66.7% estimate is a usage proxy, not a measured subscription cash saving: Codex receipts contained no confirmed USD or subscription-unit count. The wall-time and latency differences are descriptive from one run per arm. Capture acquisition measured 286 ms p50 and 303 ms p95 per frame; task completion includes the serial model calls and is not directly comparable to Skydive vendor latency claims.

Full audited data, rate-source links, token totals and per-frame rubric evidence are in [analysis.json](analysis.json).
