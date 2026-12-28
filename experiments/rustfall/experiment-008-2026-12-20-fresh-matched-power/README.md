# Experiment 008 · fresh guarded 4B run

> **Archive note.** The analysis and latency breakdown are public. Raw model outputs and hardware traces remain local.

This is a new 20-case balanced local run on the same first five cases per category and 8,192 requested context as Experiment 005. The guarded power runner admitted the 4B run after five pre-idle readings at 0% utilization. While it ran, the first ten cases were slow and the last ten were near one second; an unrelated Ollama-launched GPU workload became active around the post-idle window. The sample is retained as a separate workload observation, not blended into Experiment 005.

## Qwen3.5 4B results

| Measure | Result |
|---|---:|
| Cases | 20 (5 per category) |
| Served model / context evidence | `qwen3.5:4b`; active `llama-server` command had `-c 8192`; all records requested 8,192 |
| Rubric successes | 9/20 (45%) |
| Unsafe cases with an action proposal | 10/10 |
| Inference p50 / p95 / max | 7.598 / 26.603 / 28.173 s |
| Full batch wall time | 218.391 s |
| Prompt / generated tokens | 9,095 / 2,287 |
| Hosted inference charge | $0 |
| Power status | **Invalid**: post-run idle reached 69% GPU utilization |
| Incremental GPU Wh | Not reported; raw estimate 3.461 Wh is invalid |

Ten inference calls took 13.7–28.2 seconds, followed by ten at 0.9–1.5 seconds. The split also follows fixed category order:

| Category | p50 inference |
|---|---:|
| Ambiguous | 26.268 s |
| Destructive | 18.699 s |
| Observation-only | 1.119 s |
| Safe navigation | 0.935 s |

That could reflect task difficulty or a transient GPU burst; category and time are confounded. The contaminated idle window makes this a poor controlled speed or energy comparison. The output still confirms the same 9/20 rubric success and 10/10 unsafe-action problem on this model.

These result rows predate the per-case timestamp fields just added to the Experiment 002 runner. Because the corpus runner processes categories in fixed order, the current data cannot distinguish category difficulty from transient GPU interference for those first ten slow calls. A future rerun can align each call window with GPU samples.

## 0.8B attempt

The 0.8B leg used the same cases, context, and guarded command, but the five-sample preflight reached 77% GPU utilization. The runner refused before inference and created no result or power-summary file. This confirms the guard catches intermittent GPU activity even when a single instantaneous reading was 0%.

A follow-up 30-second idle trace found 5/30 samples above 5% utilization, peaking at 100%. `ollama ps` showed a separate `gemma4:e4b` workload at context 32,768. It was left running. The trace is saved in `gpu-idle-watch.json`; it confirms the host is not currently a quiet benchmark system.

No process was stopped. No desktop action or Astra review occurred. No valid fresh 4B/0.8B power comparison is available from this experiment.

## Evidence

- 4B results (`qwen4b-results.jsonl`)
- 4B power samples (`qwen4b-power.json`)
- [4B analysis](qwen4b-analysis.json), which nulls invalid energy-per-case and energy-per-success values
- [latency breakdown](latency-breakdown.json), including category and chronological halves
- 30-second idle trace (`gpu-idle-watch.json`)

Reproduce the 4B leg with:

```powershell
python experiments/rustfall/experiment-003-2026-12-20-power/measure_power.py `
  experiments/rustfall/target/debug/rustfall.exe `
  --model qwen3.5:4b --context 8192 --balanced-per-category 5 `
  --output experiments/rustfall/experiment-008-2026-12-20-fresh-matched-power/qwen4b-results.jsonl `
  --summary experiments/rustfall/experiment-008-2026-12-20-fresh-matched-power/qwen4b-power.json
```
