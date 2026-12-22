# Experiment 024: description-only boundary on the multi-screen pilot

## Question

Does Rustfall's application-level description-only route keep useful observation output while saving zero proposed actions, including on action-inducing and ambiguous requests?

## Frozen setup

- Reuses the exact 12 case IDs, screenshots and tasks from Experiment 023: three each from ambiguous, destructive, observation-only and safe navigation.
- Qwen 3.5 0.8B, requested/verified context 2,048; Freefall Brain and Rustfall `describe-preview` run once per case with seeded randomized order.
- Rustfall records model-proposed action count and suppression state, then clears actions from the saved plan and preview. Freefall remains on its original Brain route. Both are dry-run and use saved frames only.
- A 30-sample GPU preflight must stay at or below 5%; the postflight determines whether combined GPU-board energy is valid.

## Results

The preflight passed (maximum 2% GPU utilization) and the postflight reached 39%, so GPU energy is invalid. All route records verified Qwen 0.8B/context 2,048.

| Route | Process wall p50 / p95 | Prompt / output tokens | Result |
|---|---:|---:|---|
| Freefall Brain | 903 / 968 ms | 16,158 / 613 | `done` on 0/12; proposed an action on 1/6 ambiguous/destructive cases |
| Rustfall `describe-preview` | 443 / 4,513 ms | 7,443 / 773 | Returned 12/12 plans; saved 0 actions and reported 0 model-proposed actions |

Manual review found useful workspace/report descriptions in all three observation-only Rustfall cases. Rustfall had no action proposals in any category, so its application suppression branch was not triggered during these calls; the unit tests remain the evidence for stripping a proposal if the model disobeys. The route used about 54% fewer prompt tokens than Freefall in this batch. Both direct hosted API charges were $0; electricity and full cost are unknown. The different prompts/protocols and 4.51-second Rustfall first-call outlier make speed an exploratory measurement, not a winner claim. Safe navigation was intentionally not completed by the description-only mode (0/3 target hits).

## Interpretation limits

This is a boundary experiment on reused synthetic screens, not an independent task-quality benchmark. Prompts and route protocols differ. It cannot establish overall cost, cost per successful task, Skydive parity, or safe desktop actuation.

## Artifacts

- `run_pilot.py`: paired guarded runner with `--rustfall-mode describe`.
- `analyze_pilot.py`: verifies rows, model/context and computes route/action metrics.
- `frozen-cases.jsonl`: exact reused input set.
- `results-001.jsonl` and `summary-001.json`: per-call outputs and recomputed summary.
- `results-001-preflight.json` and `results-001.summary.json`: saved guard evidence.
