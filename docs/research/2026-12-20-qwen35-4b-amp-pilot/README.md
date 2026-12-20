# Qwen3.5-4B and amp-style guidance pilot

20 December 2026

## Decision

Use **Qwen3.5-4B** as the first open-weight model to evaluate on this machine. It is a strong current candidate for coding and agent work, runs locally on the available RTX 5070 Ti, and the Qwen release is Apache 2.0. This is a candidate recommendation, not a proven universal winner among all models near 4B.

The first paired pilot found **no gain** from a short amp-style system prompt on 12 synthetic engineering decisions: direct prompting scored 12/12; the guidance prompt scored 10/12. That is an observed change of **−16.7 percentage points**, with two cases regressing and none newly solved. It does not show a massive improvement. The pilot is too small and too easy to establish a general effect.

## Model choice evidence

The official [Qwen3.5-4B model card](https://huggingface.co/Qwen/Qwen3.5-4B) reports 55.8 on LiveCodeBench v6, 24.1 on OJBench, and 79.9 on TAU2-Bench. Those are publisher-reported scores, not independent results from this experiment. The card describes a 4B model and Apache 2.0 license. Ollama's installed `qwen3.5:4b` is digest `d8b0f5e9760c`, Q4_K_M, about 3.3 GB on disk; `ollama show` reports 4.2B parameters and vision/tool/thinking capabilities.

Gemma 4 E4B and Phi-4-mini (3.8B) are reasonable alternatives; Gemma 3 4B is another established option. Google reports 52.0 on LiveCodeBench v6 for Gemma 4 E4B, alongside audio, image and function-calling support ([Gemma 4 model card](https://github.com/google-gemma/docs/blob/main/docs/models/gemma-4/model-card.md)). The two publisher scores are not a clean cross-model ranking. Gemma E4B was also run locally: it scored 5/20 on the synthetic Rustfall visual set and 12/12 via the one-shot amp CLI decision set. These mixed results support Qwen as a practical coding candidate, not a universal winner among small open-weight models.

## Paired pilot

The frozen suite contains 12 short engineering decisions with six correct A answers and six correct B answers. Each case ran once in each arm against the same local model, using temperature 0, seed 47291, a 2,048-token context and a 32-token output cap. The direct arm received a plain answer instruction. The other arm received a concise amp-style policy about constraints, caller behavior, counterexamples, local checks and uncertainty. The answer was scored by exact option key.

| Arm | Correct | Incorrect | Score |
|---|---:|---:|---:|
| Direct prompt | 12 | 0 | 100.0% |
| Amp-style policy prompt | 10 | 2 | 83.3% |

The guided arm missed `http-query-marker` and `contact-sheet-timing`; all other pairs tied. The first run requested 4,096 context tokens while the already-running Ollama process reported 2,048. That output is preserved as `pilot-results-requested-4k.json`. The final pilot was rerun with the runner set to the observed 2,048 context, and `ollama ps` confirmed the loaded context. Results are in `pilot-results.json`.

The direct arm hit the score ceiling, leaving no room to demonstrate an improvement. These are short, synthetic multiple-choice items that expose the relevant evidence directly. They do not measure repository navigation, tool calls, code changes, test execution, repair after feedback, safety in a real agent loop, or transfer to unseen projects. One deterministic round is not a statistical estimate of general uplift.

## Actual amp CLI local-provider comparison

The project now has an explicit experimental `ollama` provider. It sends one structured request to the fixed loopback Ollama endpoint, validates the returned contribution, and never invokes tools or forwards subscription credentials. The adapter is documented in [provider reference](../../reference/PROVIDERS.md). The comparison below runs the same 12 cases directly against Ollama and through `amp run --provider ollama`; both arms use 2,048 context, temperature 0.2 and reasoning disabled. The direct arm gets the frozen prompt; the CLI arm uses the CLI's structured options and one-shot instruction. This measures the whole one-shot CLI path, not only a prompt change.

| Model | Direct Ollama | amp CLI + Ollama | Paired change |
|---|---:|---:|---:|
| Qwen3.5-4B Q4_K_M | 12/12 (100%) | 10/12 (83.3%) | −16.7 pp; 0 wins, 2 losses (both abstentions) |
| Gemma 4 E4B Q4_K_M | 11/12 (91.7%) | 12/12 (100%) | +8.3 pp; 1 win, 0 losses |

These small counts do not support a claim of massive uplift. The Qwen CLI path regressed two cases; the Gemma CLI path gained one. The result varies by model, and neither model has enough independent tasks here for a reliable general percentage. Each case ran once. Latency is not compared because first-load time and model switching distorted the first case. Raw records: [Qwen direct](direct-results-qwen3.5-4b.json), [Qwen amp CLI](amp-cli-results-qwen3.5-4b.json), [Gemma direct](direct-results-gemma4-e4b.json), [Gemma amp CLI](amp-cli-results-gemma4-e4b.json). Reproduce with `direct_model_pilot.py MODEL` and `amp_cli_pilot.py target/debug/amp.exe MODEL` after building the Ollama feature.

The first prompt-only result above (Qwen direct 12/12 vs amp-style prompt 10/12) used a separate request format and sampling setup; it remains separate evidence. None of these decision cases test an interactive coding agent, filesystem/tool workflow, repository changes or full task completion. Local inference used no external service and has no per-token API charge; electricity and hardware cost were not measured.

## Next experiment

For a useful estimate of coding uplift, freeze a held-out set of at least 20 distinct real but sanitized repository tasks. Give both arms identical file/tool access, initial failures, time and attempt budgets. Compare direct Qwen against the same Qwen with the amp workflow loaded, using executable hidden checks and a regression check for each task. Log first action, successful completion, tokens, retries and failures; report paired wins, losses and ties. Keep the final scorer blind to arm labels where practical. Run multiple rounds or tasks with varied difficulty so baseline ceiling does not hide gains.

Do not claim a general percentage uplift from this pilot. It says only that this small decision set did not benefit from the extra system prompt.

## Final review

The required amp review agreed that the initial result supports no substantial-benefit claim and does not establish general harm. It identified the exposed-evidence, ceiling-limited multiple-choice tasks as the main validity gap and recommended harder repository tasks with navigation, edits and tests, holding model/tool access constant across repeated runs. The constrained local follow-up below addresses task type but remains too narrow for a general effect estimate.

## Local repository-agent follow-up

To probe coding behavior, a constrained local tool loop used one frozen Rust task from `2026-12-20-workflow`. Both arms received identical model weights, task, paired seed, file-reading/edit tools, public test command, 32K context, 8,192-token response cap, temperature 0.2, and host-side 22-check scorer. The only arm difference was direct coding instructions versus an amp-style workflow prompt. This is **not the amp CLI**: the CLI adapter is one-shot and has no tool loop.

The starting implementation passed 17/22 checks (10/12 public, 7/10 hidden); completion required all 22. Five paired seeds ran per model. Qwen direct scored `[0,17,0,17,0]/22`; amp-style scored `[17,17,17,16,18]/22`, a mean check-score increase of 46.4 percentage points. Gemma direct scored `[17,18,10,17,17]/22`; amp-style scored `[14,18,12,17,12]/22`, a decrease of 5.5 points. **Neither arm completed the task for either model: 0/5 in every arm.** Three Qwen amp-style runs hit the output limit; none of the direct Qwen or Gemma runs did. The Qwen score lift mainly reflects avoided broken-code regressions on this one task, not verified task completion.

This is one underlying Rust issue repeated with different seeds, not five independent tasks. The current raw runs are `qwen35-agent-32k-native-v2.json` and `gemma4-agent-32k-native-v2.json`. Earlier files (`agent-study-results-1800.json`, `agent-study-results-4096.json`, `agent-study-results-16k.json`, and initial native files) are preserved history from earlier harness settings; they are not the basis for the figures above.

The evidence still does **not** show a reliable massive improvement. It suggests workflow guidance may reduce coding regressions for Qwen on this task while harming Gemma’s check score, with no change in full-task completion. A broader estimate needs many distinct held-out repository tasks. Keep these results separate from both prompt-only and one-shot CLI decision scores.

## Reproduction

With Ollama serving the exact model digest above:

```powershell
python docs/research/2026-12-20-qwen35-4b-amp-pilot/run.py
```

The script sends requests only to `127.0.0.1:11434`. It does not read repository source or send data to a remote service. The model and case list are pinned in `cases.json` and the script; reruns overwrite `pilot-results.json`.
