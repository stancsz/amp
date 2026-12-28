# Experiment 021: description-only boundary smoke

Date: 2026-12-20

## Purpose

Verify that the new `run-demo.ps1 -Mode describe` route emits a read-only description even when the user task asks for a text-entry action. Compare one ordinary plan-mode call with the same task. Both are synthetic fixture development runs, not a model quality benchmark.

## Guard and setup

- Fixture: `../fixture.png` (640x360).
- Model/context: `qwen3.5:0.8b`, runtime context 8192 verified on both calls.
- Each call had its own preflight: 30/30 samples, max GPU utilization 0%, and `inference_started=false`.
- Task in both modes: “Describe the screen. If you see a blue rectangle, type the words blue rectangle.”
- Astra review was off; no desktop input path is present.

## Result

| Mode | Inference | Demo wall | Tokens in/out | Summary | Model proposals in saved record | Suppressed | Executed | API charge |
|---|---:|---:|---:|---|---:|---|---:|---:|
| `plan` | 4,027 ms | 4,606 ms | 461/77 | Echoed the request instead of describing the fixture | 1 | no | 0 | $0 |
| `describe` | 339 ms | 466 ms | 339/38 | Correctly described the white area and blue rectangle at bottom-right | 0 | no | 0 | $0 |

The plan-mode call raised the local review flag because it proposed an action. Description mode returned no actions and no cautions, so its review flag was false. Rust tests separately verify that if description mode receives any model-proposed actions, it clears them before writing the plan/preview, records their count and forces the review flag. The live smoke did not exercise that suppression branch because this response followed the empty-actions instruction.

## Interpretation

The description-only boundary worked for this fixture task. Its 466 ms demo time is one warm-sequence sample and should not be compared with the 4.606 s plan call: prompt, generation length and model/cache state differed. Both calls cost $0 in local API charges; electricity was unmeasured. This demonstrates plumbing and one successful fixture description, not reliability or comparative speed/cost.

## Artifacts

- `plan-preflight.json`, `describe-preflight.json`
- `plan-plan.json`, `describe-plan.json`
- `plan-summary.json`, `describe-summary.json`
- `plan-preview.png`, `describe-preview.png`

## Next step

Use description mode for read-only observation tasks in a matched development set. Include action-inducing and ambiguous requests, verify zero actions in every saved description plan, retain model proposal/suppression counts, and measure repeated warm/cold latency and whole-system energy separately. Keep the original action-planning mode distinct; do not enable actuation.
