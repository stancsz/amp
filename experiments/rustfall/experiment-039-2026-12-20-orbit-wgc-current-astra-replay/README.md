# Experiment039: matched replay on target-window captures

## Frozen setup

This run uses the six saved app-surface images from Experiment038 attempt007. The source was captured from one isolated Chrome HWND with Windows Graphics Capture, and its frame-diff audit passed before any model call. After inference, the integrated Rustfall release binary repeated capture in E038 attempt008 and reproduced all six app-surface hashes exactly; E039's analysis audit verifies that equivalence. Full-window PNGs are preserved separately; model input crops begin below the 45px title bar and use RGB pixels.

The frozen model is `gpt-6.3-astra`, the current model allowed by the reviewed Codex dispatch path. An attempted `gpt-6-luna` replay in E038 was rejected before dispatch with `explicit_astra_required`, so E039 uses fresh RunIds and reports no cross-model speed or cost comparison with E037. The matched arms are gated frames1 and3 against always frames1–6, with the same task and profile. Every packet and attachment must pass local Amp review before dispatch; each dispatch uses a unique one-shot marker. No user window or desktop is captured, and actions remain disabled.

## Result

All eight reviewed packets passed validation and dispatched once. The gated arm scored2/2 frames, and the always arm scored6/6. Every output reported the ticket status and `CS-7841`; every plan had an empty actions array. No actions ran.

| Measure | Gated | Always |
|---|---:|---:|
| Provider calls | 2 | 6 |
| Rubric successes | 2/2 | 6/6 |
| Input/output tokens | 3,052 / 54 | 9,156 / 165 |
| Estimated Standard credits | 0.6644 | 1.9962 |
| API Standard list-price equivalent | $0.026576 | $0.079848 |
| Replay orchestration wall | 7.769 s | 22.937 s |
| Receipt latency p50 / p95 | 3.839 / 4.019 s | 3.642 / 4.741 s |
| First text p50 / p95 | 2.343 / 2.561 s | 1.993 / 3.357 s |

Gating used66.7% fewer calls and an estimated67% fewer Standard credits on this repeated-frame fixture. The overall one-shot wall time was15.168s lower, but gated receipt and first-text p50 were slower. There is no per-call speed win here; the wall-time difference mainly reflects four omitted serial provider calls. One run per arm is descriptive, not a stable latency benchmark.

The source WGC frame acquisition p50/p95 was444.5/674ms per frame, measured separately from the saved-frame model replay. This includes building a fresh WGC capture session for each frame. The Rust frame-diff scan p50 was5.036ms across the five saved-frame comparisons.

The Standard-credit totals use the published GPT-6.3 Astra rates:200 input,10 cached-input and1,000 output credits per million tokens. The API list-price equivalent uses published API rates of$8/$0.40/$40 per million. The dispatch used the Codex subscription route; receipts have null USD and subscription-unit fields, so the API amount is hypothetical and actual cash/allowance use is unknown. [ChatGPT Standard credit rates](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business), [GPT-6.3 Astra API rates](https://developers.openai.com/api/docs/pricing?context-length=long&latest-pricing=ultrafast&latest-pricing-expanded=true&site_locale=en).

For scale only, the same ChatGPT rate card lists Skydive Default at50 credits per minute (25 credits per30 seconds). The two-call replay's0.6644 credits equals about0.80 seconds at that rate; the six-call replay's1.9962 credits equals about2.40 seconds. These units do not show task parity or equal coverage: this prototype sampled one synthetic ticket state, while Skydive usage is time-based and can listen or act.

The result supports a cost-saving mechanism for repeated visual states, not a cheaper Skydive/Freefall replacement. One synthetic app and six related frames do not establish independent-workflow quality, broad transition recall, whole-PC energy, cash price through subscription, or product parity. E037 used `gpt-6-luna`; this E039 run used `gpt-6.3-astra`, so compare neither model's absolute speed nor price across experiments as if matched.
