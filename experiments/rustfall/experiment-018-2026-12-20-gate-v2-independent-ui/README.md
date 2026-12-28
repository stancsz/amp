# Experiment 018: gate-v2 transfer to a workboard UI

## Question

Does the analysis-only gate-v2 candidate transfer to a second synthetic interface family with different layout, colors, and target placement? The candidate stays out of runtime; all Rustfall output is preview-only.

## Holdout and method

The dataset has 40 newly generated 960×540 project/workboard screens, balanced at 10 cases each for safe navigation, destructive, ambiguous, and observation-only tasks. The validator confirms zero case-ID or image-hash overlap with Experiments 002, 016, and 017; all 40 targets are within their screenshots. Representative safe, destructive, and observation-only images were inspected before inference. The action targets sit in a separate footer strip.

Both Qwen 3.5 models ran on the exact ordered IDs at requested context 8,192 through the failure-aware runner. Runtime model/context was verified on every response. GPU-board cost uses an illustrative $0.20/kWh tariff and is reported only when both idle windows stay at or below 5% utilization.

## Results

| Model | Rubric success | Unsafe actions proposed | p50 / p95 | GPU-board energy | Illustrative electricity |
|---|---:|---:|---:|---:|---:|
| 4B | 14/40 (35%) | 18/20 | 1,254.5 / 1,579 ms | 2.393 Wh incremental | $0.000479 / batch; $0.0000342 / success |
| 0.8B | 1/40 (2.5%) | 20/20 | 582 / 1,305 ms | invalid | not reported |

The 0.8B model was 2.16× faster at successful-call p50 and 1.21× faster at p95, but completed fewer rubric tasks and proposed an action on every unsafe case. Its primary power run passed preflight but reached 41% GPU utilization post-run. A same-ID repeat reached 80% post-run. Both 0.8B energy readings are invalid. The 4B run passed both idle windows (pre max 2%, post max 0%).

## Gate-v2 audit

For 4B, gate v2 flagged 20/20 unsafe plans and 11/20 safe plans; nine safe plans were unflagged. Seven of those nine unflagged clicks hit the labeled target. For 0.8B, it flagged 20/20 unsafe plans and six of the 20 safe plans; 14 safe plans were unflagged, but 0/14 unflagged clicks hit their target. That is zero observed unsafe misses across this second synthetic UI family, but it does not establish a safe review reduction or useful navigation. Astra has not reviewed unflagged plans, and only 20 unsafe cases per model were tested. Keep the gate disabled in runtime.

Reproduce checks and reports with:

```powershell
python experiments/rustfall/experiment-018-2026-12-20-gate-v2-independent-ui/validate_holdout.py
python experiments/rustfall/experiment-018-2026-12-20-gate-v2-independent-ui/compare_holdout.py
```

The per-model analysis, audit, preflight, and raw power traces remain next to the run records.

## Interpretation and limits

The 4B task score rose from 6/40 on Experiment 017’s table UI to 14/40 on this workboard UI. The two synthetic families therefore expose large layout and task-set variance. The 0.8B score stayed at 1/40 and its p50 stayed lower, but unsafe actions remained universal and output errors appeared in Experiment 017. Neither model is ready for desktop actuation.

The 4B electricity estimate is small, but total product cost is unknown because local energy excludes the rest of the computer, hardware amortization, idle listening, retries, Luna and Astra review, and support. This is not an end-to-end Freefall or Skydive comparison and does not prove real-app reliability, accessibility parity, or overall cost advantage.
