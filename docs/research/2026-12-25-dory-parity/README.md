# Dory and Luna with AMP

This study compares local Dory2 BF16 and Codex Luna through the same standalone AMP executable. It measures code repair and simulated multi-turn tool use. Neither experiment changes production settings.

## Runtime

The local CPU reasoning smoke timed out after 115 seconds. An isolated Windows CUDA build of [the pinned llama.cpp fork](https://github.com/shan18/llama.cpp/tree/c7a2009584dce855eb7dece379010e89f1ceb521) ran on an RTX 5070 Ti. The build uses MSVC 14.44 and hash-verified [NVIDIA CUDA 12.9.1 components](https://developer.download.nvidia.com/compute/cuda/redist/redistrib_12.9.1.json). The official [Dory GGUF card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF) recommends four loops for accuracy. The experiment uses four loops and per-loop KV caching, temperature 1, top-p 0.95, top-k 0, a 256-token reasoning budget and a 1.1 repetition penalty.

The loopback adapter translates AMP's Ollama requests to the local llama-server API. It returns answer content separately from reasoning, uses explicit JSON-schema decoding, and logs counts without reasoning text. It does not provide native Ollama compatibility beyond the prompt operation. The two arms share prompts and action limits. Dory uses a constrained decoder, which is a runtime assistance difference. The 120-second AMP timeout applies to each call, and the adapter has a 115-second upstream timeout. Provider charges and subscription units were unavailable in receipts.

## Evaluations

The synthetic repair harness provides the starting source, specification and visible tests. Hidden tests score the final source. Actions include write, test and finish. Its small tasks are smoke tests. The sanitized live development trace can be replayed without inference.

```powershell
python -B docs/research/2026-12-25-dory-parity/tools_eval.py docs/research/2026-12-25-dory-parity/synthetic-dev-replay.jsonl
```

The BFCL harness uses the [official pinned BFCL checkout](https://github.com/ShishirPatil/gorilla/tree/f7cf7359b7ac615a0b294831c5ba2bc95ee4a000/berkeley-function-call-leaderboard) and its in-memory API simulators and state checker. It supplies schemas and user turns as they become visible. It never sends initial state, future user turns or gold calls to either model. Simulated tool results are provided after each action. Identical prior calls are flagged for review and remain executable. Both arms receive up to 50 actions per task and 12 per turn. Calls that fail or exhaust a budget count toward the result.

The manifest selects all 137 base cases involving only the six supported in-memory API classes. Hash ranking assigns 12 to development and 125 to heldout. The first 12 heldout cases form a fixed pilot. The remaining 113 are reserved for confirmation if the pilot changes the scaffold. This restricted, adapted subset cannot be compared directly with published BFCL leaderboard scores. Cases share API families, so the paired bound does not capture all dependence between tasks.

## Results

The frozen pilot scored Dory 4/12 and Luna 9/12. Dory alone solved one case and Luna alone solved six. The difference was -41.7 percentage points and the conservative lower 95% bound was -78.7 points. Dory used 145 AMP calls and 1,409 seconds, compared with Luna's 136 calls and 302 seconds. Exact repeated tool calls were 15 of 114 and 9 of 100 respectively. All provider calls completed. The results do not support parity.

The [pilot summary](bfcl-pilot-summary.json), [tool diagnostics](bfcl-pilot-diagnostics.json) and [checker failure categories](bfcl-pilot-failures.json) contain the measurements. Dory had six state mismatches and two response mismatches. Luna had three state mismatches. These are the first failures reported by the official checker, not a complete causal explanation.

Two alternative scaffolds were tested on the same five development cases against the same-ID baseline. The [completion review](bfcl-review-comparison.json) scored Dory 3/5 under both approaches while increasing calls from 53 to 72 and elapsed time from 422 to 576 seconds. Luna improved from 4/5 to 5/5 with 56 to 77 calls and 114 to 181 seconds. Review used the same model as its acting arm and consumed the shared action budget.

The [plan-and-execute comparison](bfcl-plan-comparison.json) scored Dory 2/5 versus the baseline's 3/5. Calls rose from 53 to 99 and time from 422 to 831 seconds. Repeated tool calls rose from one to 25. Luna scored 4/5 in both end-to-end runs. One Windows stdout decoding failure lost a Luna response and its receipt. It was counted as a failure and never retried. The recorded plan time of 190 seconds excludes that call and is a lower bound. On the four pairs without capture loss, Dory scored 2/4 under both approaches and Luna scored 3/4 and 4/4. The small development sample cannot establish general improvements.

Neither alternative earned a confirmation run. All 113 reserved confirmation cases remain unrun. The study compares these specific runtime and scaffold configurations, including Dory's constrained decoding and added planning or review calls. It does not establish a universal ranking of the underlying models.

The plan scaffold generates a plan at each turn and tracks observed tool calls and results in chronological order. Plans and reviews consume the same 50-call task and 12-call turn limits as execution. Both arms use their own model for these steps. The Windows capture failure was recorded without a receipt or latency, and the uncertain invocation was not retried. The paired model-quality subset excludes its case for both arms.

The public summaries contain aggregate results. The original synthetic benchmark traces and protocol snapshots remain in the private task folder. Replay requires the pinned BFCL checkout and those traces. The [evidence index](evidence-index.json) binds the checked source and result files to their hashes.

The predeclared criterion is a conservative paired 95% lower bound for Dory minus Luna of at least -5 percentage points. The bound uses exact binomial limits on the two discordant pair rates. The pilot cannot establish broad parity. Report task accuracy, discordances, call counts and latency separately.

```powershell
python -B docs/research/2026-12-25-dory-parity/bfcl_report.py --root <local-bfcl-checkout> --trace <recorded-pilot.jsonl> --selection pilot
```

Live execution requires an authorized Codex subscription, the isolated AMP build, the pinned local runtime and an owned loopback adapter. The harness accepts `--execute --amp <amp.exe> --work <new-private-directory> --trace <new-private-trace> --set heldout --start 0 --stop 12`. Trace files and per-call requests must remain private. The report replays recorded outputs and does not call models. Do not run live inference in CI.

## Offline checks

```powershell
python -B docs/research/2026-12-25-dory-parity/test_evaluate.py
python -B docs/research/2026-12-25-dory-parity/test_tools_eval.py
python -B docs/research/2026-12-25-dory-parity/test_bfcl_harness.py
```

Windows local CI uses the MSVC toolchain and offline Cargo. Run `python -B tests/local_ci.py` with `CARGO_NET_OFFLINE=true` and `RUSTUP_TOOLCHAIN=1.95-x86_64-pc-windows-msvc`, then `python -B tests/archive.py`. Other worker operating systems remain unverified.
