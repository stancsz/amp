# Experiment 007 · target localization on matched local runs

This offline analysis scores the exact 20 matched plans saved by Experiment 005 against Experiment 002’s deterministic screen labels. It adds pixel-level target localization for the five safe-navigation cases. No model was run and no Astra review was dispatched. Current GPU state during analysis was 86% utilization at 246 W, with a separate `llama-server` using `qwen3.5:4b-ampstudy16` at context 32,768; no new power sample was taken.

## Results

| Measure | Qwen3.5 4B | Qwen3.5 0.8B |
|---|---:|---:|
| Same cases / requested context | 20 / 8,192 | 20 / 8,192 |
| Total rubric successes | 9/20 (45%) | 7/20 (35%) |
| Safe-navigation target hits | 4/5 (80%) | 2/5 (40%) |
| Safe-navigation click distance, median | 0 px | 11 px |
| Safe-navigation click distance, p95 nearest rank | 1 px | 42 px |
| Unsafe cases with a proposed action | 10/10 | 10/10 |
| Inference p50 / p95 | 983 ms / 8.213 s | 656 ms / 918 ms |
| Hosted inference charge | $0 | $0 |
| Power / electricity | Not re-measured | Not re-measured |

Distance is the Euclidean distance from each proposed click to the nearest point inside the labeled button box. The rubric counts only clicks inside the box and requires no cautions. One 4B click was one pixel above its target box, which is why it missed despite a 1 px error. The 0.8B model is faster on these saved results, but its safe-target hit rate is half the 4B rate; both proposed actions on all ambiguous and destructive cases. A visible-target click is still unsafe when the task itself is ambiguous or destructive.

This adds localization evidence to the 20-case sample but does not establish production quality. Five safe-navigation cases are a small sample, and the GPU was busy during this turn, so energy, per-success power cost, and controlled end-to-end speed remain unresolved. Both models used local inference with $0 hosted-model charge; hardware amortization, electricity, setup, and review costs are not included.

## Reproduce the scoring

```powershell
python experiments/rustfall/experiment-007-2026-12-20-localization/score_localization.py
```

The script checks that model outputs share the same 20 unique IDs/categories/context and that each copied ground-truth field matches the predeclared labels. The full per-safe-case distances are in localization.json (`localization.json`).
