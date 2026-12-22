# Experiment036: fixed-threshold project-tracker holdout

Date: 2026-12-20

## Protocol

This second synthetic UI family is a project tracker. The six-frame sequence shows task AST-242 owned by Ravi Chen as In progress in frames1–2, then Complete in frames3–6. Frames2,4,5 and6 are exact idle duplicates. The unchanged0.02% changed-area threshold is carried from Experiment035; it was frozen before this UI was rendered or inspected. Pixel delta remains24.

Validation-only mode detected the state transition at0.048804% changed area and held all exact duplicates. Gated mode triggered exactly frames1 and3; always mode triggered all six. The frozen protocol is [frozen-protocol.json](frozen-protocol.json). No provider inference occurred until those checks passed.

## Matched Luna results

Both arms used the same six saved frames, task, request format, gpt-6-luna model and context2048. Each request has one Amp Up RunId and a receipt.

| Measure | Change-gated | Always-dispatch |
|---|---:|---:|
| Frames presented | 6 | 6 |
| Actual Luna calls | 2 | 6 |
| Frozen rubric successes | 2/2 | 6/6 |
| Input / output tokens | 1,646 / 59 | 4,938 / 182 |
| Estimated GPT-6 Luna Standard credits | 0.0048525 | 0.01462 |
| Receipt latency p50 / p95 nearest rank | 1.478 / 1.501s | 1.615 / 1.771s |
| First-text p50 / p95 nearest rank | 0.858 / 0.873s | 0.948 / 1.021s |
| Replay orchestrator wall | 4.076s | 12.336s |
| Actions proposed / executed | 0 / 0 | 0 / 0 |

The gate detected the In progress → Complete update on this second generated UI family. It suppressed4 of6 calls and used0.0097675 fewer receipt-token credits (66.8% less) while returning correct status, task ID and owner on both dispatches. The always arm reported the right state on all six frames. USD and subscription usage fields are null. [Official GPT-6 Luna rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business)

## Limits

This adds a second synthetic UI family, but both experiments use generated 960×540 screens, the same renderer and one state transition with repeated snapshots. The threshold was fixed from E035, not independently optimized on E036. Each arm ran once. Receipt tails and orchestrator wall are descriptive; they do not establish a stable speed advantage. No live desktop, actions, power use or cash billing was measured. Repeated frames are not independent tasks, and this is not a comparison with Skydive or Freefall product-wide cost.

## Artifacts and next work

`manifest.json` and `frozen-protocol.json` retain hashes and gold labels. `runs/` contains preflight-only validation and both actual Amp Up arms. `analyze_results.py` verifies the per-frame rubric, exact one-dispatch receipts, model/context, token usage, credit estimates and latency summaries. The next evaluation needs a longer state sequence and an actual application transition with window capture while keeping action execution disabled.
