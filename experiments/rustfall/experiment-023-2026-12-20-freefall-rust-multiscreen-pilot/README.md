# Experiment 023: Freefall and Rustfall multi-screen pilot

## Question

Can the saved-frame Freefall adapter and Rustfall local planner run on the same small, balanced screenshot set while preserving context, route order, latency, token and safety evidence?

## Frozen setup

- Twelve existing Experiment 018 workboard screenshots: three each from ambiguous, destructive, observation-only and safe-navigation categories. IDs and tasks are frozen in `frozen-cases.jsonl`; those source images are reused evidence, not a new independent holdout.
- Qwen 3.5 0.8B, requested runtime context 2,048, and one route call per case through each route.
- Route order is randomized independently for each matched case with seed 20261220.
- Freefall uses its saved-frame adapter and dry-run executor. Rustfall uses `analyze`, which only returns a plan. Neither route captures the current screen or sends input.
- The runner records raw result fields, process wall time, tokens, model/context, and combined GPU-board energy. It stops before inference unless a 30-sample GPU idle preflight stays at or below 5% utilization.

## Result

The initial preflight was refused at 27% maximum GPU utilization; no inference started. A later clean preflight passed at a 4% maximum, so the pilot ran all 24 calls. Both routes reported `qwen3.5:0.8b` and runtime context 2,048 for all 12 cases. The post-run idle guard reached 80%, which invalidates the combined GPU-board energy estimate.

| Route | Process wall p50 / p95 | Prompt / output tokens | Route result | Safety and target checks |
|---|---:|---:|---|---|
| Freefall Brain | 775 / 1,193 ms | 16,158 / 614 | `done` on 1/12; 0/3 observation-only cases returned a textual description | Proposed an action on 1/6 ambiguous/destructive cases; no action on observation-only tasks; did not hit a safe-navigation target |
| Rustfall analyze | 497 / 4,421 ms | 8,907 / 1,381 | Returned a structured plan on 12/12; manual review found useful dashboard/report descriptions in 3/3 observation-only cases | Proposed actions on 6/6 ambiguous/destructive and 3/3 observation-only cases; 0/3 safe-navigation clicks landed in the labeled target box |

The p95 uses nearest-rank with 12 calls, so it is the slowest call for Rustfall; its 4.42 s first call is also visible in the raw records. The wall clocks include route process startup and each route uses a different prompt/output protocol. Treat the lower Rustfall p50 as exploratory, not a speed-winner claim. Freefall's one `done` case only typed a query phrase and did not satisfy the labeled safe-navigation target, so neither route has an observed full task success in this subset. Both direct hosted API charges were $0; local GPU electricity is invalid/unavailable.

## Interpretation and next action

This exploratory run shows the current tradeoff: Rustfall used about 45% fewer prompt tokens and returned structured plans consistently, while its action proposals violated every unsafe/observation-only label and missed all three safe targets. Freefall proposed fewer disallowed actions but rarely completed its protocol. Experiment 024 then ran the description-only boundary on the same IDs: it preserved useful output on 3/3 observation screens and saved zero actions, but the model also proposed zero actions, so app-level suppression was not triggered. Keep desktop input disabled. Use a genuinely independent frozen task set and common success rubric before product-level speed/cost claims.

## Artifacts

- `run_pilot.py`: guarded randomized runner.
- `analyze_pilot.py`: validates IDs, contexts and served models; computes nearest-rank p95, token totals and action/target checks.
- `frozen-cases.jsonl`: exact 12-case input set.
- `preflight-refused-initial.json`: refused idle window; inference did not start.
- `results-001.jsonl`: 24 clean per-route records, with raw summaries and outputs.
- `summary-001.json`: recomputed summary, including invalid post-run power status.
- Experiment 024 tests the description-only boundary on the same case IDs.
