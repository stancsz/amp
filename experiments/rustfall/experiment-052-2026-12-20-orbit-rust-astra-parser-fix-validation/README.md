# Experiment052: post-fix Rust/Amp event validation

## Frozen protocol

See frozen-protocol.json (`frozen-protocol.json`). One initial frame from the generated invoice UI is sent through the Rust `amp-watch-window` route with the gpt-6.3-astra reviewed profile. The request and exact client-area PNG are locally validated immediately before dispatch. The run uses one fresh HWND and one unique one-shot marker.

## Result

The final release binary exited0 and emitted one complete event plus a summary. The selected HWND produced one captured frame, one gate trigger, and one reviewed provider dispatch. The response and receipt IDs matched the one-shot marker; the receipt reported `dispatch_count: 1`, `synthetic: false`, and `served_model: gpt-6.3-astra`. The full receipt profile matched the frozen profile.

The parsed result was invoice `INV-731`, `$8,240.00`, Pending. It reported zero proposed actions, one caution about generated test data, and zero executed actions. There were no dropped or coalesced frames.

| Measurement | Result |
| --- | ---: |
| Rust watcher-to-event time | 6,231 ms |
| Capture | 259 ms |
| Amp local validation | 965 ms |
| Amp process wall | 4,990 ms |
| Receipt elapsed | 4,971 ms |
| First text | 3,265 ms |
| Input / output / cached tokens | 1,612 / 50 / 0 |

The receipt returned no estimated or confirmed USD and no subscription units. The 6.231s is one end-to-end observation measurement; it is not a stable speed estimate. The 4.971s receipt time differs from E051's 3.974s one-shot result, which shows why one-run latency should stay descriptive.

### Published-rate estimate

At the published Standard rates, these 1,612 input and 50 output tokens correspond to **0.3724 ChatGPT credits** for GPT-6.3 Astra. The separate API Standard list-price equivalent is **$0.014896**. Applying Luna's published rates to the same token counts gives a **counterfactual** 0.004655 credits or $0.0001862 API list-price equivalent, an 80× rate difference. Luna was not called in E052; E050's reviewed Codex route rejected Luna before dispatch. The E052 receipt reports no actual USD or subscription units, so none of these values are confirmed spend. Tokenization and output length may also differ by model. [Official ChatGPT rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) · [OpenAI API pricing](https://developers.openai.com/api/docs/pricing). The formulas and source rates are preserved in cost-estimate.json (`cost-estimate.json`).

audit_run.py (`audit_run.py`) checks the saved request validation, response, receipt, marker, event and summary without making another provider call.

## Limits and next work

This confirms that the fixed summary-array parser can emit a complete Rust event on one generated invoice UI through the reviewed Astra route. It does not validate Luna: [Experiment050](../experiment-050-2026-12-20-orbit-rust-luna-one-shot/README.md) records `explicit_astra_required` with zero provider dispatches. Experiment053 later added an explicit API route, but the current API key was rejected before a model response. One app and one request do not establish broad task quality, task completion speed, actual cash cost, whole-route energy, or Skydive/Freefall parity. Next, after the API key is corrected locally, run one fresh Luna request and then test repeated transition-sensitive work in independent app families.
