# Dory 2.0 with AMP versus Luna with AMP

The one-shot pilot does not match Luna. Dory solved 5 of 10 cases and Luna solved 10 of 10. Both used AMP’s decision interface. The result covers a small, manually selected multiple-choice set and does not establish general agent performance.

## Measured results

| Configuration | Correct | Total latency | Median latency |
| --- | ---: | ---: | ---: |
| Dory 2.0 BF16, four loops, AMP | 5/10 | 179,968 ms | 10,019 ms |
| GPT-6 Luna, AMP | 10/10 | 11,895 ms | 952.5 ms |
| Dory with one verifier-guided repair per failure | 6/10 | 323,314 ms including first attempts | — |

The five repair calls recovered case 6 only. Cases 0, 3, 4 and 5 remained wrong. Repairs added 143,346 ms. The verifier uses task-specific algorithms and semantic checks, so it supplies substantial external help. It receives no gold answer ID when evaluating a choice. The model receives the prior choice and a diagnostic hint without the gold ID. All five repairs used previously observed development cases. There is no holdout result.

The two models used the same public questions and options, AMP's low-effort decision interface and one request per attempt. Dory used a CPU-only Windows llama.cpp build, four model-native recurrent loops and per-loop KV caching. Reasoning was disabled. Luna used the Codex provider with low effort. Its internal compute is unknown. The latency figures include process overhead and differ in deployment, hardware and prompt caching. They do not establish equal-compute performance. No billing or subscription-unit data was available. Model token counts use different tokenizers.

The paired trace contains 20 completed, non-synthetic, single-dispatch receipts. Dory reported 1,907 input and 20 output tokens. Luna reported 1,627 input and 137 output tokens. All model output was limited to selecting one option. The pilot did not test autonomous coding, tool use or long-form advice. The decision consultation used Sol once, receipt `56a3d582c0040e1d4790c235712c57e3`, and recommended matched arms with and without AMP. This run measured the two AMP arms and verifier repair only. The without-AMP arms remain unmeasured.

## Evidence and replay

The original Ollama attempt is preserved in `trace.jsonl`. Ollama 0.40.25 recognized the GGUF metadata but returned HTTP 500 with `unknown model architecture: 'dory2'` during inference. The successful run used a loopback adapter and NVIDIA's pinned llama.cpp revision instead. `allowlist.patch` records the two changes to an isolated AMP copy, including the adapter port. No production provider behavior was changed.

Replay the recorded results without inference.

```powershell
python -B docs/research/2026-12-25-dory-amp/pilot.py docs/research/2026-12-25-dory-amp/trace-smoke.jsonl docs/research/2026-12-25-dory-amp/trace-rest.jsonl
python -B docs/research/2026-12-25-dory-amp/repair.py --baseline docs/research/2026-12-25-dory-amp/trace-smoke.jsonl docs/research/2026-12-25-dory-amp/trace-rest.jsonl --trace docs/research/2026-12-25-dory-amp/trace-repair.jsonl
```

The first replay validates packet hashes, recorded scores and model receipts. The second recomputes the task-specific verifier and checks repair packet hashes. `build-manifest.json` identifies source files for the isolated binary. Its SHA-256 was `5366c38ea22a46d8cbcd000dab8d26c097b996ace9783b61b5e3126a42a7caea`. The checkout was already dirty at commit `a365c410cc8ffdf3aa26a02877a4d88ee6f5674b`. The manifest identifies that working version and is not a replacement for its source.

## Reproduction

Use a separate copy of the matching checkout. Apply `allowlist.patch` there and build with `cargo +1.95-x86_64-pc-windows-msvc build --offline --locked --features codex,ollama`. The isolated binary's 13 unit tests passed with the schemas and test fixtures copied into the build directory. The patch routes local requests to port 11435.

Build [llama.cpp at the pinned revision](https://github.com/shan18/llama.cpp/tree/c7a2009584dce855eb7dece379010e89f1ceb521) with CMake and MSVC. The CPU build used `-DGGML_CUDA=OFF -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF`, then `cmake --build build-cpu --config Release --target llama-server --parallel 6`.

Obtain the [official BF16 GGUF](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF). Start `llama-server` with its local file and these arguments.

```text
-m MODEL.gguf --alias dory --host 127.0.0.1 --port 18080
--ctx-size 2048 --parallel 1 --threads 6 --threads-batch 6 -ngl 0
--jinja --reasoning off
--override-kv dory2.num_loops=int:4,dory2.recurrent_kv_cache_mode=str:per_loop
```

Start `python -B docs/research/2026-12-25-dory-amp/adapter.py` in a separate local process. Run the pilot only with authorization for the Codex subscription request. Use a new trace and private work directory. The smoke and remaining cases were run separately.

```powershell
python -B docs/research/2026-12-25-dory-amp/pilot.py NEW-SMOKE.jsonl --execute --amp PATH-TO-ISOLATED-AMP.exe --work PRIVATE-SMOKE --start 0 --stop 1
python -B docs/research/2026-12-25-dory-amp/pilot.py NEW-REST.jsonl --execute --amp PATH-TO-ISOLATED-AMP.exe --work PRIVATE-REST --start 1 --stop 10
python -B docs/research/2026-12-25-dory-amp/repair.py --baseline NEW-SMOKE.jsonl NEW-REST.jsonl --trace NEW-REPAIR.jsonl --execute --amp PATH-TO-ISOLATED-AMP.exe --work PRIVATE-REPAIR
```

New inference can differ from the recorded results. Do not repeat requests automatically after uncertain dispatch. Stop both local listeners after the experiment. The measured run stopped them.

## External evidence

NVIDIA's [Dory 2.0 research page](https://research.nvidia.com/labs/nemotron/dory2.0/) reports AIME25 74.8 at one loop and 94.6 at four, and SWE-bench Verified 47.1 and 65.5 respectively. NVIDIA reports a lower estimated cost per solved task at two loops on 10 of 13 benchmarks. These are vendor measurements under different protocols and do not establish a comparison with Luna.

The [GGUF model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF) documents the loop override and pinned runtime. The [llama.cpp support pull request](https://github.com/ggml-org/llama.cpp/pull/32766) was a draft when inspected.

## Local verification

Windows, MSVC toolchain `1.95-x86_64-pc-windows-msvc`, commit `a365c41` with a dirty working tree. `python -B tests/local_ci.py` passed with offline Cargo and a fresh temporary Cargo home. `python -B tests/archive.py` passed with 53 records, 52 dispatches and 50 completions. Ubuntu jobs were not run. Live inference is excluded from CI.

## Next experiment

Use a fresh held-out set of executable coding and tool-use tasks. Compare Luna + AMP with Dory + AMP at two and four loops, with reasoning enabled and a fixed per-task budget. Include Dory without AMP and a verifier-only control to measure what AMP adds. Score hidden tests, regressions, wall time and all attempts per solved task. Test GPU offload separately and record hardware. The current pilot cannot establish parity on these workloads.
