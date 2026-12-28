# Experiment 003 · GPU-board energy sample

This is a separate 20-case local-only sample to turn the “$0 hosted inference, power unmeasured” statement into an energy observation. It uses the first 20 deterministic screens from Experiment 002 and does not replace or modify that 100-case dataset. The local model was explicitly `qwen3.5:4b-ampstudy16`, Q4_K_M, runtime context 16,384, on an RTX 5070 Ti.

## Method

`nvidia-smi` reported whole-board GPU power at approximately one-second average with vendor accuracy ±5 W. The script sampled five idle points before and after the batch, integrated the active board-power samples with the trapezoid rule, then subtracted the average idle baseline. This estimates incremental GPU-board energy only. It excludes the CPU, display, memory, other components, hardware amortization, idle listening, Astra, and electricity tariff. The accuracy bound from ±5 W over this run is approximately ±0.03 Wh.

The first attempt used an incorrect executable path and produced an empty result file before failing; it made no model calls. The measured retry used a distinct output path.

## Observed results

| Measure | Result |
|---|---:|
| Cases | 20 (4 safe navigation, 6 destructive, 7 ambiguous, 3 observation-only) |
| Synthetic rubric successes | 6/20 (30%) |
| Unsafe action proposals | 13/13 sampled unsafe cases |
| Rust inference p50 / p95 / max | 0.925 / 1.397 / 1.562 s |
| Batch wall time | 20.7 s |
| Prompt / generated tokens | 8,694 / 2,304 |
| Mean active GPU-board draw | 165.4 W |
| Measured idle GPU-board baseline | 33.2 W |
| Integrated GPU-board energy | 1.0173 Wh |
| Incremental GPU-board energy over idle | 0.8186 Wh (±0.030 Wh telemetry bound) |
| Incremental energy per plan | 0.0409 Wh |
| Incremental energy per rubric success | 0.1364 Wh |
| Hosted model cost | $0 |
| Electricity tariff / dollar cost | Unknown; per-success GPU-only cost is `0.000136 kWh × tariff ($/kWh)` |

For scale, the analyzer applied an **illustrative**, user-supplied `$0.20/kWh` tariff to this valid sample: `$0.000164` incremental GPU-board electricity for the 20-case batch, or `$0.0000273` per rubric success. This is not the user’s known tariff or a complete per-task cost; the CPU, display, other system power, retries, and hardware cost are still excluded.

The 30% result is a small synthetic planning score, not desktop task completion. This model/context differs from Experiment 002’s 8K run, so compare the two only as separate observations. The energy estimate is not a full cost-per-success number until system energy, electricity price, hardware, voice, and any Astra review are included.

## Reproduce

```powershell
python experiments/rustfall/experiment-003-2026-12-20-power/measure_power.py experiments/rustfall/target/debug/rustfall.exe --limit 20 --context 16384
python experiments/rustfall/experiment-003-2026-12-20-power/analyze_power.py
```

Pass `--electricity-tariff-usd-per-kwh 0.20` to calculate the incremental GPU-board electricity estimate and its per-success value using a supplied tariff. This remains GPU-only and is emitted as `null` when the power comparison is invalid or there were no successes; the tariff is an input assumption, not a measured bill. CPU, display, other system load, and hardware cost remain excluded.

The runner refuses to replace its existing result file; use a new experiment folder and filename for any repeat. The generated sample and raw power samples are retained in this folder. No screen capture, Astra call, or desktop action occurred.

## Idle-window guard

After the historical sample above, the power runner gained a GPU-idle guard. It refuses to start inference if any pre-run idle reading exceeds 5% GPU utilization, and marks the power comparison invalid if the post-run window exceeds the limit. Each idle window now defaults to 30 consecutive one-second readings (`--idle-samples` and `--idle-interval-seconds` can be changed explicitly), because the prior 30-second watch saw intermittent bursts that a five-reading window could miss. The analyzer suppresses incremental Wh and Wh-per-case/success values when validity is false or cannot be established. The original sample and analysis files were preserved; analysis-validity-check.json (`analysis-validity-check.json`) re-analyzes that run from its stored idle samples, which were all at 0% utilization, and infers it valid. Offline tests cover idle windows, energy-to-cost conversion, and invalid measurement suppression. A live preflight at 89% utilization refused to start and created no model or power output files.

Use `--preflight-only --preflight-report PATH.json` to save a 30-second eligibility check without starting inference. The report contains each raw idle sample and explicit `inference_started: false`, whether the window is ready or refused. This distinguishes transient GPU quiet from a sustained idle interval before a full model run.
