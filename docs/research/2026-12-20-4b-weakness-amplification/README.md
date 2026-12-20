# 4B weakness and amp workflow experiment

## Question

Can amp's focused task framing, local verification, and one bounded correction make small open-weight models more useful on tasks they commonly miss? This experiment distinguishes first-pass output from the result after a shared verifier and one correction call. Amp does not change model weights; any gain here comes from the workflow around the model.

## Why these task areas

Published evaluations show headroom in complex instructions, long prompts, structured output, and evidence grounding. NVIDIA's E4B model card reports AgentIF in the low 20s and IFBench around 59 for Qwen3.5-4B and Nemotron E4B; its task-specific local Q4 comparison reports long-context and grounded-fact scores below 60 and 43 respectively for the compared 4B models. These are publisher-reported results with different benchmark harnesses and precisions, not direct predictions of this experiment. [NVIDIA model card](https://build.nvidia.com/nvidia/nemotron-3.5-bolt-e4b/modelcard) · [NVIDIA E4B benchmark page](https://research.nvidia.com/labs/nemotron/Nemotron-3.5-Bolt-E4B-4GB/).

IFEval is built around independently verifiable instruction constraints, while LongBench includes multi-document and long-context QA; those benchmarks informed the first and third slices here. [IFEval paper](https://arxiv.org/abs/2311.07911) · [LongBench paper](https://aclanthology.org/2024.acl-long.172/).

The local suite has 100 deterministic, synthetic tasks, balanced across four slices:

- 25 multi-constraint selection and exact-format tasks.
- 25 ordered multi-step arithmetic tasks.
- 25 near-context-limit joins across asset, user, and manager tables.
- 25 evidence-chain tasks, including missing and conflicting sources that require abstention.

The grader uses exact JSON values. The prompts and gold answers are stored separately in `tasks.jsonl`; only prompts are sent to models. Preparation checks verify all gold answers pass and empty outputs fail.

## Paired protocol

Both arms use the actual `amp run --provider ollama` path, the same task, model, output cap, temperature, 8K requested context, and one possible correction. The direct arm asks for the answer. The amp-policy arm asks the model to extract constraints, break down steps, check evidence, test a counterexample, and validate its output. After an incorrect first answer, both arms receive the previous answer and the same generic independent-check failure signal, then get one correction call. First-pass scores isolate the wording effect; final scores measure one shared verification-and-repair opportunity plus the arm-specific correction framing.

Each completed dispatch is checked against its actual `served_model`, single-dispatch receipt, model digest, and Ollama `/api/ps` model/context. A run is not scored if the live model or context differs. Provider `insufficient` is accepted only when the task's gold answer is the requested abstention. Provider interruptions remain unscored failures and are never retried.

This is a focused local stress test, not a representative human-work sample or a test of multi-turn tool execution. The fixed one-repair loop is an experimental workflow; amp's normal CLI remains one bounded request per call. HumanEval+ results in the sibling `2026-12-20-qwen4b-extensive-coding` folder are a separate coding slice and are not combined with this weakness-suite result.

## Models

| Ollama tag | Local digest prefix | Notes |
|---|---:|---|
| `qwen3.5:4b` | `d8b0f5e9760c` | Qwen3.5 4B |
| `gemma4:e4b` | `dc35e8d9c606` | Gemma E4B |
| `nemotron-3.5-bolt:e4b` | `69f2be39b309` | Nemotron 3.5 Bolt E4B, 4B effective / 8B total |

Nemotron was published after the other two and is a relevant current candidate. Its model card lists an OpenMDW license agreement and Apache 2.0 additional information; check the model-specific terms for a deployment. [NVIDIA model card](https://build.nvidia.com/nvidia/nemotron-3.5-bolt-e4b/modelcard).

## Artifacts

- `weakness_benchmark.py`: deterministic task generation, actual CLI dispatch, runtime checks, and scoring.
- `tasks.jsonl`: frozen synthetic prompts and hidden gold values; SHA-256 is printed on preparation.
- `runs/`: full paired outputs, receipts, live context observations, and scores.
- `runs-incomplete/`: preserved aborted runs that do not count in final results.
- `pilot-*`: preserved smoke runs; not part of the full-suite totals.
- `analyze.py` and `summary.json`: integrity checks and paired comparisons after the full run.

Live inference is prohibited in CI.

## Results

All 300 task pairs passed the integrity check: 100 unique tasks per model, two arms per task, one dispatch per attempt, expected model digest, and observed 8K context for every scored attempt. Interrupted or incomplete provider responses remain failures and were not retried.

| Model | Direct first pass | Amp-policy first pass | Direct after one repair | Amp-policy after one repair | Paired first-pass wins / losses / ties |
|---|---:|---:|---:|---:|---:|
| Qwen3.5-4B | 28/100 (28%) | 35/100 (35%) | 41/100 (41%) | 41/100 (41%) | 8 / 1 / 91 |
| Gemma 4 E4B | 51/100 (51%) | 50/100 (50%) | 55/100 (55%) | 53/100 (53%) | 3 / 4 / 93 |
| Nemotron 3.5 Bolt E4B | 45/100 (45%) | 42/100 (42%) | 51/100 (51%) | 43/100 (43%) | 2 / 5 / 93 |
| **All models** | **124/300 (41.3%)** | **127/300 (42.3%)** | **147/300 (49.0%)** | **137/300 (45.7%)** | **13 / 10 / 277** |

Across the 300 initial pairs, amp-policy wording gained three tasks, or 1.0 percentage point. After one repair opportunity, it finished ten tasks behind direct wording, a 3.3-point difference. The first-pass paired count was nearly even; this is not evidence of a large gain.

| Slice | Direct first pass | Amp-policy first pass | Direct after repair | Amp-policy after repair |
|---|---:|---:|---:|---:|
| Constraint following | 43/75 (57.3%) | 48/75 (64.0%) | 48/75 (64.0%) | 50/75 (66.7%) |
| Multi-step arithmetic | 2/75 (2.7%) | 3/75 (4.0%) | 8/75 (10.7%) | 3/75 (4.0%) |
| Long-context joins | 20/75 (26.7%) | 20/75 (26.7%) | 24/75 (32.0%) | 20/75 (26.7%) |
| Grounded evidence | 59/75 (78.7%) | 56/75 (74.7%) | 67/75 (89.3%) | 64/75 (85.3%) |

The clearest first-pass gain was on constraint following: five additional successes across 75 pairs. There was no gain on long-context joins, and the amp-policy repair wording did worse on arithmetic and evidence recovery. The shared external checker and correction opportunity helped the direct arm by 23 completions (7.7 points), compared with ten completions (3.3 points) in the amp-policy arm. The checker-and-repair loop was implemented by this benchmark harness; it is not an automatic amp CLI feature.

The arithmetic slice also exposed a format problem separately from calculation. Qwen's first-pass output visibly contained the gold number in 5/25 direct and 6/25 amp-policy cases, but none of those answers met the strict JSON-only checker; after one repair, six direct answers passed and zero amp-policy answers passed. This secondary diagnostic searches the response for the stated final number and is weaker than the exact grader. Gemma and Nemotron each returned a valid JSON shape for all 25 arithmetic tasks but had only one or two exact answers. This suggests output validation can catch format failures, but it cannot solve the underlying arithmetic misses.

## Practical interpretation

- Use amp's focused request and local output validation when a task has explicit constraints. The measured improvement was modest and concentrated in Qwen's constraint slice; Gemma and Nemotron did not show a broad gain.
- Do not ask a 4B model to be its own calculator or long-context join engine. The measured success rates were very low for arithmetic and low for multi-table joins. Add a deterministic calculator, retrieval step, or task-specific checker outside the model where the work allows it.
- Grounded answers and abstentions did better than the hardest reasoning slices, but first-pass accuracy still left failures. Preserve source evidence and verify answerable claims locally.
- Among these three models, Gemma had the highest direct score after one repair (55/100), with Nemotron next (51/100) and Qwen at 41/100. This is only a 100-task synthetic suite, not a general model leaderboard.

As a separate popularity snapshot from the Hugging Face API on 2026-12-20, the official Qwen3.5-4B repo had 1,385 likes and 3,471,033 downloads in the last 30 days; NVIDIA Nemotron E4B had 805 likes and 230,771 downloads; Gemma E4B had 568 likes and 351,456 downloads. These are model-page signals, not quality scores. [Qwen](https://huggingface.co/Qwen/Qwen3.5-4B) · [Nemotron](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB) · [Gemma](https://huggingface.co/google/gemma-4-E4B).
