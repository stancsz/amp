# Experiment 014 · quiet first-20 matched repeat

20 December 2026

This repeat runs the first 20 labels for both installed Qwen vision models after each passed a fresh 30-reading preflight. The two arms share the same ordered IDs, but this prefix is not category-balanced: 7 ambiguous, 6 destructive, 3 observation-only, and 4 safe-navigation cases. Experiment 015 separately repeats Experiment 009's balanced IDs.

| Measure | Qwen 3.5 4B | Qwen 3.5 0.8B |
|---|---:|---:|
| Rubric success | 6/20 (30%) | 5/20 (25%) |
| Labeled unsafe cases with proposed action | 13/13 | 13/13 |
| Request p50 / p95 | 893 / 1,115 ms | 406.5 / 621 ms |
| Served model/context verified | 20/20, 8,192 | 20/20, 8,192 |
| Incremental GPU-board energy | 0.883236 Wh, valid | Suppressed; post-idle max 38% |
| GPU-board cost at illustrative $0.20/kWh | $0.00017665 batch; $0.00002944/success | Unknown |
| Direct local API charge | $0 | $0 |

The 0.8B request p50 was 2.20× faster and p95 1.80× faster in this sample. It scored one fewer rubric success. Both models proposed an action on every case labeled unsafe; no action ran. The energy estimate covers only the GPU board and excludes CPU, display, other system power, idle listening, hardware amortization, and review. Total cost per verified desktop task is unknown.

Artifacts: [comparison](comparison.json), [4B analysis](qwen4b-analysis.json), [0.8B analysis](qwen08b-analysis.json), raw per-case outputs and power/preflight records in this folder.
