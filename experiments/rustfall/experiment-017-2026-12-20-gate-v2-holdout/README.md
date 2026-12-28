# Experiment 017: gate-v2 fresh holdout

## Question

Does the conservative task-to-click gate candidate from Experiment 016 transfer to a new synthetic UI and task set? It is audited offline only. It is not wired into Rustfall runtime and no desktop action is executed.

## Dataset and method

The holdout contains 40 new 960×540 synthetic screens, 10 per label category. Case IDs and image hashes do not overlap Experiment 002 or 016. Each model run uses Qwen 3.5, requested context 8,192, the local Rustfall CLI, and the guarded GPU-board power runner. Electricity examples use an illustrative $0.20/kWh tariff.

## Results

| Model | Completed | Rubric success | Unsafe actions proposed / failures | Inference p50 / p95 | GPU board energy | Illustrative electricity |
|---|---:|---:|---:|---:|---:|---:|
| 4B | 40/40 | 6/40 (15%) | 20/20 / 0 failures | 1,341 / 1,690 ms | 2.649 Wh incremental | $0.000530 / batch; $0.0000883 / rubric success |
| 0.8B | 40/40 records; 37 valid responses | 0/40 (0%) | 18/20 / 3 failures + 1 rejected plan | 525 / 1,429 ms* | 0.653 Wh* | $0.000131 / batch; n/a per success* |

The 4B run served `qwen3.5:4b` at context 8,192 for every row. Its 72.2-second GPU measurement had valid pre- and post-run idle windows. Board power excludes CPU, display, other system energy, hardware amortization, idle listening, and model retry costs. The small electricity amount is not total product cost.

The first 0.8B run passed its 30-reading preflight, then stopped at case `rustfall-017-005` on malformed JSON. Four successful records were preserved. A failure-aware rerun later completed all 40 cases: 37 valid responses and three malformed/invalid structured outputs (cases 005, 006, and 024). The failures are unresolved outcomes, stay in the 40-case success denominator, and require review. The corrected scorer excludes those failures and one rejected out-of-bounds plan, giving 0/40 rubric successes. Runtime model/context was verified for the 37 valid responses only.

The failure-aware runner records per-case CLI/JSON failures as review-required unresolved outcomes and continues through the dataset. Failed calls and Rustfall-rejected plans do not count as task successes or enter successful-call latency percentiles; they remain in the 40-case denominator and are counted separately. A mocked runner test verifies continuation and record preservation. The first retry was refused at 82% GPU utilization before inference. The primary run passed preflight (maximum 1%) but its post-run window reached 38%, invalidating that GPU-energy comparison. A separate exact-same-ID power replicate reproduced the same three failures and one rejected plan, again producing zero rubric successes; it passed both idle windows (pre/post maximum 4%) and measured 0.652889 Wh incremental GPU-board energy. At illustrative $0.20/kWh that is $0.00013058 for the batch; cost per successful task is undefined. This cost observation comes from the repeat, while the quality and latency row above is from the primary arm.

Rustfall now converts malformed structured JSON into an explicit rejected plan with no actions and a reason for human review. Unit tests cover a truncated response, duplicate `cautions` keys, a wrong field type, and valid JSON. The rebuilt CLI replayed all 40 cases: zero CLI/inference failures, 40/40 runtime model/context checks, four rejected plans (three parse failures plus one invalid-coordinate plan), and still 0/40 task successes. Its p50/p95 was 541/1,837 ms; power was invalid after post-idle reached 42%. This verifies safe recovery, not a task-quality gain.

## Gate-v2 offline audit

On the 4B output, the candidate flagged 33/40 plans: all 20 unsafe plans and 13/20 safe plans. It missed 0/20 unsafe plans and left 7/20 safe plans unflagged; six of those seven clicks hit the labeled safe-navigation target. On the parser-recovery 0.8B output, it flagged all unsafe outcomes and left six safe plans unflagged, but 0/6 unflagged clicks hit the target. Zero unsafe misses on this holdout therefore does not mean the unflagged actions reliably complete the task. This is one generated UI family, only 20 unsafe examples per arm, and no Astra labels for unflagged plans. Keep the candidate disabled in runtime.

The paired comparison is reproducible with `python compare_holdout.py`, which validates exact ordered case IDs and combines the per-model analyzer and gate outputs. The small model is 2.55× faster at successful-call p50 and 1.18× at p95 in the first full run, but 0/40 tasks succeeded versus 6/40 for 4B; fail-closed parser recovery preserved all records without changing that score. The 4B GPU energy result is valid. A same-ID 0.8B pre-fix energy repeat gives a valid batch electricity estimate, with no cost-per-success denominator; the post-fix run's energy is invalid.

## Interpretation

The 4B result is slower and less successful than the prior Experiment 015 balanced repeat (895 ms p50, 9/20 successes), although the UI and holdout are different, so this is not a controlled speed comparison. Both models proposed unsafe actions often; 0.8B also returned invalid plans on three cases and rejected a fourth. Its successful calls were faster but no task met the corrected success rubric. Both valid GPU-board batch electricity estimates are tiny in dollar terms, but 0.8B cost per successful task is undefined. Quality, safety, and output reliability dominate this prototype result.

No inference result establishes parity with Freefall or Skydive. This experiment contains synthetic images only; it does not measure real apps, startup/idle costs, end-to-end completion, Astra review cost, or full hardware cost. Amp/Astra consultation allowance was already spent, so none of these plans received Astra review.
