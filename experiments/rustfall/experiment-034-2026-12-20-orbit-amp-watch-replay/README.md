# Experiment034: Orbit change gate through Amp Up and Luna

Date: 2026-12-20

## Setup

`amp-watch-replay.ps1` replays saved image paths through Rustfall's `frame-diff` gate and invokes the existing Amp Up wrapper once for each initial or triggered frame. Each provider request keeps its own RunId, request, attachment, receipt and preview. The replay supports `gated` and `always` modes, and `-ValidateOnly` exercises the Amp request/attachment path without provider inference. It reads only saved synthetic frames; it does not capture a desktop or execute actions.

The controlled sequence used the same E030 synthetic billing dashboard image three times and the observation task “Describe the visible invoice and identify whether INV-483 is listed.” The gate threshold was pixel delta24 and changed area0.1%. The exact frame SHA-256 was `8739fcf7b180576d847514b35b73755df328872c2e58f4dfee68fae8203158e0` for all three frames.

## Results

| Route | Frames | Planned requests | Actual Luna requests | Evidence |
|---|---:|---:|---:|---|
| Gated validate-only | 3 | 1 | 0 | Amp validated one attachment/request; frames2–3 held |
| Always validate-only | 3 | 3 | 0 | Amp validated all three per-frame request packets |
| Gated Luna smoke | 3 | 1 | 1 | One completed gpt-6-luna receipt; frames2–3 held |

For the single actual Luna call, the receipt reports 825 input,0 cached input,45 output tokens,2,156ms receipt latency and1,243ms to first text. Amp Up process wall was2,183ms; the replay orchestrator took2,955ms including setup and validation overhead. The model correctly identified Maple Hosting invoice INV-483 as due Friday for$1,240.00. It proposed0 actions and executed0.

The paid smoke used the debug Rustfall binary, whose two image comparisons took45,567µs and45,862µs. A separate release-binary validation-only replay measured654µs for each of two identical-frame scans. Use the release binary for future speed comparisons; the paid smoke's orchestrator time is not an optimized end-to-end benchmark.

Using the current published GPT-6 Luna Standard rates (2.5 credits/M uncached input,0.25/M cached input,12.5/M output), this receipt estimates `(825×2.5 + 0×0.25 + 45×12.5)/1,000,000 = 0.002625` usage credits. Receipt USD and subscription-unit fields are null, so cash cost is unknown. [Official rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business)

## Limits

Only the gated arm made a model request. The always-dispatch run was validate-only, so 3-to-1 is evidence of planned call suppression on three identical saved frames, not a paired billed-cost or task-quality comparison. No transition was present; transition recall and meaningful task-completion time were not measured. The orchestrator time includes local validation and is not a model-latency measurement. No live screen was captured and no action was executed.

The per-run evidence and computed analysis are in [gated-luna-smoke-001](runs/gated-luna-smoke-001/analysis.json); validation summaries are in `runs/gated-validate-005/` and `runs/always-validate-004/`.

## Next step

Use an isolated application and a frozen sequence with both unchanged frames and annotated meaningful transitions. Run matched always-dispatch and gated arms only when transition frames are properly paired; measure task rubric, calls, receipt credits, first useful response, full task time and valid power. Keep actions disabled.
