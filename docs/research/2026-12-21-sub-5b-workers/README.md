# Small workers for amp · 2026-12-21

Start with **Qwen3.5-2B** for short instructions from Astra. It supports images and text and has a smaller footprint than the 4B candidates. Use **Qwen3-4B-Instruct-2507** as a non-thinking text baseline. For a fixed set of tools, **FunctionGemma-270M** is the most interesting fine-tuning experiment.

These are candidates for evaluation. No head-to-head amp run established a winner for this workflow.

## Popularity among ten candidates below 5B total parameters

The Hugging Face model API supplied rolling 30-day downloads and cumulative likes for each linked repository on the date above. Separate quantizations are excluded. Downloads can include repeated automated fetches and do not measure task success or unique users.

| Model | Downloads | Likes | Proposed role |
|---|---:|---:|---|
| [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | 13,136,196 | 1,107 | Direct text instructions without thinking |
| [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | 3,471,033 | 1,390 | Visual task baseline |
| [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) | 2,104,798 | 534 | Routine text and screenshot tasks |
| [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) | 1,719,314 | 897 | Classification and extraction |
| [Phi-4-mini](https://huggingface.co/microsoft/Phi-4-mini-instruct) | 305,714 | 894 | Alternative text baseline |
| [LFM2.5-1.2B](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct) | 50,132 | 673 | Measure local latency and memory |
| [FunctionGemma-270M](https://huggingface.co/google/functiongemma-270m-it) | 13,056 | 1,163 | Fine-tune on a small tool vocabulary |
| [Nanbeige4.2-3B](https://huggingface.co/Nanbeige/Nanbeige4.2-3B) | 9,570 | 859 | Tool selection and error recovery |
| [NeoHorse-1-4B](https://huggingface.co/TokenRhythm/NeoHorse-1-4B) | 2,258 | 198 | Coding and tool workflows |
| [Toolcall-2B](https://huggingface.co/ajvikram/toolcall-2b) | 172 | 0 | Generate one tool call with arguments |

## What the public results suggest

The [NeoHorse comparison](https://huggingface.co/TokenRhythm/NeoHorse-1-4B) reports BFCL v4 scores of 67.28 for Nanbeige, 61.79 for NeoHorse and 61.02 for Qwen3.5-4B. On IFBench, NeoHorse led those three at 65.33, followed by Qwen at 60.33 and Nanbeige at 55.00. Nanbeige counts only non-embedding parameters in its 3B label. Its weights total about 4.17B, and layer reuse makes latency worth measuring separately.

The [Toolcall-2B author](https://huggingface.co/ajvikram/toolcall-2b) reports 83.25 on non-live single-turn BFCL v4 tasks versus 60.08 for Qwen3.5-2B in the same setup. Multi-turn scores were only 22.12 and 17.75 respectively. These subset scores cannot be compared directly with the overall scores above.

## Proposed amp comparison

Give each worker the same short Astra instructions, available tools and output budget. Include tasks with missing arguments where the correct response is to ask for clarification. Have Rust validate the tool and arguments before execution in a fixture. Score the resulting state and any unintended changes. Report first-pass success, unnecessary calls, escalations and elapsed time per accepted task including failures. Compare text and screenshot tasks separately.
