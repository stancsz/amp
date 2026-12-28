# Experiment044: watcher-to-Amp Astra replay

This experiment takes the two exact PNGs emitted by the passing Experiment043 Rust `watch-window` run and sends each through Amp’s reviewed Codex route using the currently permitted `gpt-6.3-astra` model, context2048. Every exact packet/attachment is Amp-validated before either provider call. The replay is post-capture, not a live provider callback inside the watcher. No actions are executed.

The frozen protocol and expected states are in frozen-protocol.json (`frozen-protocol.json`). Each request has a unique one-shot RunId and preserves its review fingerprint, receipt and attached image. A failed dispatch is never retried.

## Result

Both exact packets passed Amp review validation before inference. The two watcher-saved states passed the rubric (2/2): AST-242 was reported In progress on frame1 and Complete on frame3. Both plans had an empty action list; no action was executed.

| Measure | Triggered frames |
|---|---:|
| Astra calls | 2 |
| Input / output tokens | 3,244 / 61 |
| Estimated Standard credits | 0.7098 |
| Hypothetical API Standard list-price equivalent | $0.028392 |
| Receipt latency p50 | 3.327 s |
| First text p50 | 2.024 s |
| Amp process wall, both serial calls | 6.689 s |
| Confirmed subscription USD / units | unavailable / unavailable |

The separate Rust watcher stage sampled six frames in 3.204s, at capture p50/p95 81/267ms and diff p50/p95 2,070/2,754µs, saving only the two triggered images. These model calls were replayed after the watcher finished. The stage timings should not be added into a claimed live user completion latency. The API list-price number is hypothetical, not the Codex subscription charge.

Full per-frame receipts, hashes, rates and limits are in analysis.json (`analysis.json`).
