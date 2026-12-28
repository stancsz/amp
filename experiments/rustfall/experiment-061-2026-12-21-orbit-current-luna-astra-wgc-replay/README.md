# Experiment 061: current Luna/Astra matched WGC replay

## Frozen comparison

This replay uses two previously captured and zero-provider-call-preflighted Windows Graphics Capture sequences: the support ticket from E038 and project tracker from E040. Each has six saved frames, two exact visual states, and one transition at frame 3. The unchanged Rust frame-diff policy is pixel delta 24 and changed area 0.02%.

Both gpt-6-luna and gpt-6.3-astra use the current Codex-enabled Amp release, context 2048, low effort, and the same byte-identical per-application request across all frames and both arms. The gated arm sends frames 1 and 3; the always arm sends all six. This produces 32 one-shot dispatches. Source hashes, gate output, request packets, Amp review validations, unique markers, receipts, and responses are preserved.

The Codex sign-in is used without OPENAI_API_KEY or a custom endpoint. Each response is an observation-only JSON object. No actions are executed.

## Acceptance

- Both source manifests and preflights match their frozen SHA-256 values; all image hashes match.
- Rust recomputes only frame 3 as a changed frame in each sequence at the fixed threshold.
- Eight distinct model/image requests pass local Amp review before any provider dispatch.
- Each planned call uses a unique marker and records one receipt; no marker is retried after uncertainty.
- Served model, exact task reference/status, token usage, receipt and first-text latency, actions, and rate estimates are independently audited.
- Receipt-confirmed USD and subscription units remain separate from published credits and API-list equivalents.

## Results

The current Codex route completed all 32 one-shot dispatches: 16 calls per model, with every receipt identifying the requested served model. The four gated state checks and 12 always-dispatch checks passed for each model. All 32 plans proposed zero actions. Both models used 24,168 input tokens and zero cached tokens; Luna generated 544 output tokens and Astra 479.

| Model and arm | Calls / rubric passes | Standard credits, estimated | API list equivalent, not billed | Receipt p50 / p95 | First text p50 / p95 | Sum of Amp process wall |
|---|---:|---:|---:|---:|---:|---:|
| Luna gated | 4 / 4 | 0.016730 | $0.0006692 | 1.815 / 2.236 s | 1.319 / 1.609 s | 25.483 s |
| Luna always | 12 / 12 | 0.050490 | $0.0020196 | 1.712 / 7.457 s | 1.130 / 1.377 s | 27.264 s |
| Astra gated | 4 / 4 | 1.3194 | $0.052776 | 2.734 / 5.896 s | 2.455 / 5.372 s | 18.642 s |
| Astra always | 12 / 12 | 3.9932 | $0.159728 | 3.365 / 5.146 s | 2.933 / 4.897 s | 41.234 s |

Across the two saved sequences, gating used four calls per model instead of 12, a 66.7% reduction. Receipt-token estimates fell 66.86% for Luna and 66.96% for Astra. At the current published Standard rates, the 16 Luna calls total 0.06722 estimated credits and $0.0026888 API-list equivalent; the 16 Astra calls total 5.3126 estimated credits and $0.212504 API-list equivalent. Luna's token-priced equivalent is 98.73% lower on this exact saved-frame set with the same input-token total. The Codex receipts returned no confirmed USD or subscription units, so these values do not represent observed billing.

Receipt p50/p95 and first-text p50/p95 do not show a consistent latency win from gating. One Luna call had 19.564 seconds of local Amp process wall while its provider receipt took 2.153 seconds; this first-call outlier dominates the gated Luna process-wall sum. Provider receipt time, first-text time, and full Amp process wall are therefore reported separately. The whole 32-call serial matrix took 113.566 seconds.

All listed percentiles are nearest-rank summaries over related frame observations: n=4 gated and n=12 always per model. Duplicate frames are not independent tasks. This is a replay after capture, not live watcher latency, independent task accuracy, actual subscription billing, whole-PC energy, or Skydive/Freefall parity. Published rates were checked on 2026-12-21 against the [ChatGPT Standard rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) and [API pricing](https://developers.openai.com/api/docs/pricing).

## Limits

This is a current-build same-image replay, not a live desktop watcher or independent task study. The two UI families each contain repeated frames for only one status transition. Arm percentile tails describe these related calls and are not stable model benchmarks. Whole-PC energy, billed subscription cost, real-app success, and Skydive/Freefall parity remain unmeasured.

## Run

    python experiments/rustfall/experiment-061-2026-12-21-orbit-current-luna-astra-wgc-replay/run_replay.py preflight
    python experiments/rustfall/experiment-061-2026-12-21-orbit-current-luna-astra-wgc-replay/run_replay.py dispatch
    python experiments/rustfall/experiment-061-2026-12-21-orbit-current-luna-astra-wgc-replay/audit_replay.py
