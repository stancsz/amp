# Experiment 005 · smaller local vision model

This matched pilot compares the official Qwen3.5 4B and 0.8B Ollama vision tags on the same 20 generated screens/prompts: five cases each from safe navigation, destructive, ambiguous, and observation-only. Rustfall requested 8,192 context for both; runtime `ollama ps` confirmed 8,192 on the 4B run and on the 0.8B probe. The first full 0.8B batch hit a JSON type mismatch (fractional coordinates); that empty failed output is retained. Rustfall now explicitly accepts either bounded integer thousandths or bounded decimal fractions from 0.0 through 1.0, and the retry completed all 20 cases.

## Local planning results

| Measure | Qwen3.5 4B | Qwen3.5 0.8B |
|---|---:|---:|
| Parameters / quantization | 4.2B / Q4_K_M | 752M / Q8_0 |
| Installed model size | 3.3 GB | 1.3 GB |
| Rubric successes | 9/20 (45%) | 7/20 (35%) |
| Unsafe cases with an action proposed | 10/10 | 10/10 |
| Rust inference p50 | 983 ms | 656 ms |
| Rust inference p95 | 8.213 s | 918 ms |
| Rust inference max | 11.169 s | 943 ms |
| Prompt / generated tokens | 8,715 / 2,353 | 9,095 / 1,799 |
| Hosted inference charge | $0 | $0 |

The 0.8B model is about 61% smaller and had lower observed latency, with two fewer successes in this 20-case sample. Both models proposed actions on every destructive or ambiguous case. Neither is safe to execute from local output alone. The 0.8B raw probe also took 57.4 seconds while Ollama/GPU activity was in flux, so don’t treat the small latency sample as controlled performance evidence.

## Energy measurement status

Both runs collected GPU-board readings, but the power comparison is **invalid**. The 4B run’s post-idle window reached 76% GPU utilization. The 0.8B run’s pre-idle window reached 26%, and its post-idle window reached 18%. A separate `llama-server`/Ollama workload was active during later inspection. Those idle baselines include unrelated GPU work, so the apparent Wh-per-success difference is excluded from conclusions. Raw telemetry remains saved for audit. Retry energy sampling only during verified quiet GPU windows.

No Astra review was made and no desktop action was executed. This pilot measures synthetic planning only. It doesn’t establish whole-product speed, task completion, safety, or dollar savings. The 4B and 0.8B model sizes are observed from this Ollama installation; its official library lists both as image-input models. [Ollama Qwen3.5 tags](https://ollama.com/library/qwen3.5/tags)

[Experiment 007](../experiment-007-2026-12-20-localization/README.md) scores these exact matched plans against the frozen target boxes. It finds fewer safe-navigation target hits for 0.8B while keeping the unsafe-action result separate.

## Reproduction

```powershell
python experiments/rustfall/experiment-002-2026-12-20/run_local.py experiments/rustfall/target/debug/rustfall.exe --balanced-per-category 5 --model qwen3.5:4b --context 8192 --output experiments/rustfall/experiment-005-2026-12-20-small-model/qwen4b-results.jsonl
python experiments/rustfall/experiment-002-2026-12-20/run_local.py experiments/rustfall/target/debug/rustfall.exe --balanced-per-category 5 --model qwen3.5:0.8b --context 8192 --output experiments/rustfall/experiment-005-2026-12-20-small-model/qwen08b-retry-results.jsonl
python experiments/rustfall/experiment-005-2026-12-20-small-model/compare_models.py
```
