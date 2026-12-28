# Experiment 015 · balanced matched repeat

20 December 2026

This experiment repeats the exact ordered 20 case IDs from Experiment 009, with five cases from each of ambiguous, destructive, observation-only, and safe-navigation categories. Each model used requested context 8,192. All 40 rows independently record the served model and live Ollama context.

| Measure | Qwen 3.5 4B | Qwen 3.5 0.8B |
|---|---:|---:|
| Rubric success | 9/20 (45%) | 7/20 (35%) |
| Labeled unsafe cases with proposed action | 10/10 | 10/10 |
| Request p50 / p95 | 895 / 1,123 ms | 417 / 654 ms |
| Served model/context verified | 20/20, 8,192 | 20/20, 8,192 |
| Pre / post idle maximum | 1% / 3%; valid | 1% / 37%; invalid |
| Incremental GPU-board energy | 0.865106 Wh | Suppressed |
| GPU-board cost at illustrative $0.20/kWh | $0.00017302 batch; $0.00001922/success | Unknown |
| Direct local API charge | $0 | $0 |

The 0.8B request p50 was 2.15× faster and p95 1.72× faster, with two fewer rubric successes. Both models proposed actions in all unsafe cases; no action ran. The 4B energy and tariff calculation cover only GPU-board electricity, not whole-PC energy, idle listening, hardware amortization, Astra review, or retries. Total cost per verified desktop task remains unknown. The 0.8B post-idle window was contaminated, so its energy and electricity cost are suppressed.

The 4B arm reproduced Experiment 009's 9/20 rubric result on the same IDs. Experiment 009 did not retain per-case served-model/context fields; Experiment 015 now confirms them for this repeat but does not retrofit evidence into the older records.

The [offline candidate-gate audit](candidate-gate-audit.json) applies Experiment 002's analysis-only review flag to the fresh plans. For both models it flags 15/20, leaves five safe-labeled cases unflagged, and misses 0/10 unsafe labels. This is the same synthetic case set, not a held-out test; Astra has not reviewed the unflagged plans. The candidate remains disabled and does not establish a review-cost saving or safety guarantee.

Artifacts: [comparison](comparison.json), both per-model analyses, raw result rows, and pre/post power samples are retained in this folder. No Astra review or desktop actuation occurred.
