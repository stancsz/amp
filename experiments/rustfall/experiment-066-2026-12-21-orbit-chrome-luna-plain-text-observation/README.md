# Experiment 066 — Orbit Chrome Luna plain-text observation

E066 verifies the parser correction after E065's completed Luna response was lost at Orbit's strict JSON parser. It also replays that saved response through the selected Amp Up adapter with inference disabled.

## Protocol and route

The frozen protocol uses a new Chrome profile and a generated local-only support ticket. `E066-LOCAL-042` starts at `Pending review` and changes once to `Resolved` after eight seconds. The route is Orbit's Rust `amp-watch-window`, which calls the Codex-enabled Amp CLI directly. The live watcher does not invoke `amp-up.ps1`; that adapter is checked separately by replaying E065's preserved response.

The 28-frame capture-only preflight produced two triggers, at frames 1 and 5. I inspected the saved images: they show the exact initial and changed states. The changed area was 0.9644%; actions were zero. Capture p50/p95 was 151/189 ms, comparison p50/p95 was 253,945/300,106 µs, and the full preflight took 19.255 s. These values are from one diagnostic sequence.

## Live result

The live run completed one two-state synthetic workflow. Orbit captured 28 frames, sent two unique requests, accepted both plain-text responses, and recorded no attempt errors, queue drops, coalesced triggers, or actions.

| Visible state | Frame | Queue wait | Validation | Amp process | Receipt | First text | Tokens in/out |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pending review | 1 | 0 ms | 1,218 ms | 5,568 ms | 5,548 ms | 4,165 ms | 1,613 / 19 |
| Resolved | 5 | 4,475 ms | 1,267 ms | 2,873 ms | 2,855 ms | 1,105 ms | 1,613 / 19 |

The first observation event was accepted 7.576 s after watcher start; the changed-state event was accepted at 12.156 s. The watcher returned at 18.491 s (outer process wall 18.818 s). The second state waited behind the first request. The fixed 28-frame capture also continued for about 6.3 seconds after the second response, so this run does not establish an end-to-end speed win. See analysis.json (`analysis.json`).

## Cost

The two receipts contain 3,226 input and 38 output tokens, with no cached input. At the [current GPT-6 Luna Standard rates](https://developers.openai.com/api/docs/models/gpt-6-luna) of $0.10 per million input tokens, $0.01 per million cached input tokens, and $0.50 per million output tokens, that is a conditional API-list equivalent of **$0.0003416** for this one two-state workflow. The receipts report `confirmed_usd: null` and `subscription_units: null`, so this is not an observed Codex subscription charge or invoice. The rate snapshot was checked on 2026-12-21; see the [OpenAI pricing page](https://developers.openai.com/api/docs/pricing).

## Amp Up adapter replay

The E065 saved request, input image, and plain-text response were replayed through `amp-up.ps1` under a fresh replay RunId. The adapter recorded `response_format: plain_text`, created an action-free Orbit preview, and reported zero proposed, preview, or executed actions. Request, image, and response copies were byte-identical. The replay created no new receipt or one-shot marker, and its Amp process wall time is null. `audit_amp_up_replay.py` validates this without inference.

## Limits and next step

This is one synthetic Chrome workflow, not a customer workflow or Skydive/Freefall parity test. It does not establish stable speed, cost per success, whole-system energy, or actual subscription billing. The live watcher still calls Amp directly; a shared live adapter boundary remains open. The saved capture includes the Chrome title frame although the request metadata currently calls it a client-area crop; correct that wording before wider use. Next, measure a bounded live demo that stops after its accepted state sequence, then compare full workflow latency and confirmed billing on an authorized real-app task.

Offline audits:

```powershell
python experiments/rustfall/experiment-066-2026-12-21-orbit-chrome-luna-plain-text-observation/audit_live.py
python experiments/rustfall/experiment-066-2026-12-21-orbit-chrome-luna-plain-text-observation/audit_amp_up_replay.py
```
