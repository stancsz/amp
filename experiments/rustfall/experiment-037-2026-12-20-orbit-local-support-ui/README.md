# Experiment037: Orbit gate on a browser-rendered support UI

## Frozen setup

This experiment uses a self-contained local support-ticket page rendered by the installed headless Chrome binary. Playwright changes the page state and captures six 960×540 viewport images: Open, an exact Open duplicate, Resolved, and four total Resolved frames. It does not read or capture the user's desktop, contact a network service, or execute input.

The task, UI states, gold labels, model, context, renderer and gate threshold were frozen in `frozen-protocol.json` before rendering. The threshold is E035's0.02% unchanged. Release `frame-diff` must detect the Open → Resolved transition and hold all exact duplicate frames before any Luna request. Expected triggers are frames1 and3 in gated mode and frames1–6 in always mode. A failed preflight means no inference.

## Result

The first browser render had a clipped activity panel and is preserved under `runs/render-attempt-001/`. The corrected layout fits both status and activity details in view. The final six screenshots have exactly two hashes: frames1–2 Open and frames3–6 Resolved. Release `frame-diff` used E035's fixed threshold without retuning. It held all four exact duplicates and detected the Open → Resolved transition at0.9010417% changed pixels. Gated triggers were frames1,3; always triggers were frames1–6. Both Amp validation-only arms passed before inference and dispatched zero requests.

Both actual runs served `gpt-6-luna` at context2048. Gated dispatched2 requests and scored2/2 states; always dispatched6 and scored6/6 snapshots. Every plan identified ticket CS-7841 and its state. Both arms proposed and executed zero actions.

| Measure | Gated | Always |
|---|---:|---:|
| Luna requests | 2 | 6 |
| State rubric | 2/2 | 6/6 |
| Input/output tokens | 1,658 / 67 | 4,974 / 172 |
| Estimated Standard credits | 0.0049825 | 0.0145850 |
| Receipt latency p50/p95 | 1,877 / 2,283ms | 1,732 / 1,868ms |
| First-text p50/p95 | 1,175.5 / 1,471ms | 941 / 1,447ms |
| Replay orchestration wall | 4.978s | 13.143s |

Gating used66.7% fewer calls and an estimated65.8% fewer Standard credits. Credits use the published GPT-6 Luna Standard token rates (2.5 input,0.25 cached input,12.5 output credits per million); receipt USD and subscription units are null, so these are not cash-cost measurements. [OpenAI rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business)

The lower replay wall is consistent with skipping four provider calls, but receipt and first-text percentiles do not show a speed advantage for gating. Each arm ran once and the gated arm has only two calls; these timings are descriptive. Repeated screenshots are the same two UI states, not six independent tasks. This was a local browser-rendered synthetic app, not OS-level window capture or an independently maintained app. It does not establish real desktop transition recall, end-to-end workflow success, USD cost, whole-PC energy, or Skydive/Freefall parity.

Raw one-dispatch receipts, responses, plans, previews, wrapper summaries, and the first disabled-provider validation attempt are preserved under `runs/`. The first validation attempt used a Codex-disabled default Amp binary and stopped before inference; the successful validation used the current Codex-enabled build.
