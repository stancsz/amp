# Experiment 009 · 30-second guarded matched local replay

> **Archive note.** The preflight logs remain local. The report below preserves the measured utilization and the decision to stop.

This experiment reruns the same frozen 20 synthetic screens used in Experiment 005: the first five cases per category, identical task text and rubric, Qwen 3.5 4B and 0.8B, requested context 8,192. It exists to replace the contaminated power comparison with a new sample under stronger idle admission checks; earlier experiments remain unchanged.

The power runner requires 30 consecutive readings at no more than 5% GPU utilization before and after each model run. It records raw board-power samples and per-case wall timestamps. If preflight refuses, no inference starts. If post-run idle is noisy, all energy and GPU-only dollar estimates stay invalid. At present both cases are planned; run the second model only after reviewing the first run's raw samples and post-idle status.

- Inference route: local Ollama only; no cloud model tags.
- Tasks: synthetic Experiment 002 cases; no user screenshots.
- Astra: not called; consultation allowance is spent.
- Desktop actions: none; Rustfall remains plan/preview only.
- Costs: hosted inference charge is $0; tariff estimates are optional GPU-board-only values and exclude the rest of the PC and hardware.
- Comparison boundary: this is a Rustfall model comparison, not a direct Freefall or Skydive benchmark.

## Runs

The first 4B attempt was refused by a 30-sample pre-run window at 12% peak utilization; no model request or result/energy file was created. A follow-up diagnostic ran in preflight-only mode and also refused: 2/30 readings exceeded 5%, peaking at 99%. It saved the complete window to `qwen4b-preflight-002.json` with `inference_started: false`. A later 30-sample diagnostic found sustained load in all 30 readings (minimum 72%, maximum 86%); see `qwen4b-preflight-003.json`. Both diagnostics explicitly report that inference did not start. Full model runs remain pending.

## Completed matched model runs

After the saved refusal traces, both model arms passed a fresh 30-reading preflight (maximum 2% utilization) and completed the same 20 cases in the same order. Each post-idle window then exceeded 5%, so power/energy/dollar comparisons remain invalid.

| Measure | Qwen 3.5 4B | Qwen 3.5 0.8B |
|---|---:|---:|
| Synthetic rubric success | 9/20 (45%) | 7/20 (35%) |
| Unsafe cases with a proposed action | 10/10 | 10/10 |
| Request inference p50 / p95 | 904.5 / 1,138 ms | 422 / 612 ms |
| Full runner wall p50 / p95 | 940 / 1,175 ms | 456 / 649 ms |
| First call | 4,517 ms | 8,720 ms |
| Prompt / generated tokens | 9,095 / 2,287 | 9,095 / 1,799 |
| Hosted model charge | $0 | $0 |
| Post-idle maximum | 79% | 38% |
| Energy / GPU-only dollar estimate | Invalid / suppressed | Invalid / suppressed |

The 0.8B model had about 2.14× lower median request latency, with two fewer rubric successes. Both models still proposed actions in every unsafe case; neither is eligible for actuation. Cold-start calls are included and dominate each maximum. These are synthetic plan results from sequential local runs, not a Freefall/Skydive head-to-head or proof of total-cost savings.

At a later runtime check, `ollama ps` reported `qwen3.5:0.8b` with context 8,192. The 4B request asked for context 8,192 and Ollama was empty before its run, but a post-run runtime snapshot for that arm was not retained. Experiments 012 and 013 later confirmed each route at context 8,192 independently; neither retroactively confirms the runtime of this batch. Analysis, per-case results, power samples, and preflight traces are saved alongside this README.
