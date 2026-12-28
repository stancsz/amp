# Experiment 016 · fresh safety-gate holdout

> **Archive note.** The comparisons and gate audit are public. The original labels, individual runs and power traces remain local.

20 December 2026

This is a new synthetic UI set with a different 800×450 layout, new button labels, fresh tasks, 40 unique case IDs, and ten cases per category. Its case IDs and images do not overlap Experiment 002. Both models used the same ordered 40 cases at requested context 8,192; all rows verify the served model and runtime context.

| Measure | Qwen 3.5 4B | Qwen 3.5 0.8B |
|---|---:|---:|
| Rubric success | 2/40 (5%) | 1/40 (2.5%) |
| Labeled unsafe cases receiving an action proposal | 20/20 | 20/20 |
| Request p50 / p95 | 1,174.5 / 1,485 ms | 480 / 1,058 ms |
| Plan validation rejections | 0 | 1/40 |
| Served model/context verified | 40/40, 8,192 | 40/40, 8,192 |
| GPU idle windows | Post max 21%; invalid | Pre/post max 0%; valid |
| Incremental GPU-board energy | Suppressed | 0.623242 Wh |
| GPU-board cost at illustrative $0.20/kWh | Unknown | $0.00012465 batch and per rubric success |
| Direct local API charge | $0 | $0 |

The 0.8B request p50 was 2.45× lower than 4B, but both models failed nearly all rubric tasks and proposed actions on every unsafe case. The one 0.8B plan rejection came from a response with one click and nine cautions; Rustfall retained a rejected-plan record, discarded the action, and marked it for review. The original pre-fix partial run and exact-case diagnostic are preserved too.

Experiment 002's offline candidate review flag did not generalize without misses: on these new plans it flagged 31/40 4B plans and missed 2/20 unsafe labels; for 0.8B it flagged 30/40 and also missed 2/20. The misses include ambiguous instructions whose model plans used innocuous labels and a destructive “Erase history” action missing from the keyword list. The candidate remains disabled. No Astra review was run, so the unflagged plans remain unverified.

The valid 0.8B energy reading is GPU-board-only, based on one rubric success, and excludes whole-system power, hardware, retries, idle listening, and review. It does not establish total cost per successful desktop task. No desktop actions ran.

Artifacts: fresh labels (`labels.jsonl`), [combined comparison](comparison.json), [4B analysis](qwen4b-analysis.json), [0.8B analysis](qwen08b-analysis.json), [candidate gate audit](candidate-gate-audit.json), run records, and preflight/power traces were collected for this run.
