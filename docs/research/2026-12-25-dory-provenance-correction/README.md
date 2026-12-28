# Model identity correction

The GPU-attested pilot did **not** run Dory2. The file whose SHA-256 starts `3e4cb141` has GGUF metadata `general.architecture=qwen3` and `general.name=Qwen3 4B Thinking 2507`. Its file type is Q4_K medium. The Ollama Qwen3 4B manifest references the same digest. The name `dory2:bf16` used by the experimental adapter was an alias and cannot establish model identity.

The [GPU pilot protocol](../2026-12-25-dory-gpu-attested/protocol.json) pins that digest. The private GPU pilot `server.log` lines 23, 25 and 31 identify the loaded file, architecture and name. Its SHA-256 is `f05d5f7479105dd7dc6cede30426c1aa7a7f54fd2961ead10c92ae57877b358a`, as recorded in [runtime evidence](../2026-12-25-dory-gpu-attested/runtime-evidence.json). The [identity check](verify_identity.py) reads the GGUF header directly, hashes the entire file and verifies the log against the recorded hash. GPU placement evidence for this run remains evidence of Qwen3 placement.

The [issue confirmation](../2026-12-25-dory-issue-confirmation/protocol.json), [path feedback](../2026-12-25-dory-path-feedback/protocol.json) and [retrieval](../2026-12-25-dory-retrieval/protocol.json) protocols also request the same digest. Their Dory labels cannot substantiate Dory results. Historical startup and per-request identity evidence varies. Do not infer actual placement or model execution for each historical request from a requested hash alone. Other historical runs require individual provenance checks. All original results remain available as recorded.

NVIDIA describes Dory2 as a hybrid model with a shared 24-layer recurrent block and one to four loops. NVIDIA reports SWE-bench Verified 47.1 at one loop and 65.5 at four under its own evaluation protocol. These are vendor results. The [official GGUF card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF) identifies the BF16 artifact. Its published [file metadata](https://huggingface.co/api/models/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF?blobs=true) at repository revision `a08b6fd522cfca5b2a5d63cb075073da944125c9` lists `NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16.gguf` with SHA-256 `9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17`. The [BF16 config](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16/blob/d6a003a0790b0bf3b9b03a3b3f9e452b4b50d5be/config.json) identifies `dory2`, 14 input, 24 recurrent and 14 output layers, and four configured recurrent loops. See the [NVIDIA overview](https://research.nvidia.com/labs/nemotron/dory2.0/) and [paper](https://arxiv.org/abs/2610.12582).

The local Qwen3 artifact has no Dory recurrent block. Its effective Dory loop count is inapplicable. No Dory loop setting can turn those weights into Dory. The standard local Ollama manifests and Hugging Face cache were checked for Dory names and the official digest was absent from the Ollama blob location. This does not establish absence elsewhere on disk.

## Offline identity guard

Run `python -B dory_guard.py MODEL` before a future research run. It requires the pinned official BF16 GGUF hash, Dory2 architecture and name, and `dory2.num_loops=4`. Missing metadata and aliases are rejected. The guard reports configured loops and explicitly leaves runtime execution unverified.

The official card pins llama.cpp revision `c7a2009584dce855eb7dece379010e89f1ceb521`. At that revision, [the converter](https://github.com/ggml-org/llama.cpp/blob/c7a2009584dce855eb7dece379010e89f1ceb521/conversion/dory2.py) writes the checkpoint's recurrent count to GGUF and [the runtime](https://github.com/ggml-org/llama.cpp/blob/c7a2009584dce855eb7dece379010e89f1ceb521/src/models/dory2.cpp) reads and uses that count when building the graph. This is static source evidence. A future run must also attest the loaded artifact and effective runtime configuration. The guard alone cannot prove a server used the checked file or executed the graph.

The guard was tested with synthetic headers and the existing Qwen3 file. The official Dory artifact was unavailable locally, so a positive end-to-end check on that file remains unverified.

## Reproduce

Run `python -B verify_identity.py MODEL PRIVATE_GPU_RUN` with the local blob and the private GPU pilot directory. No model is loaded. The official metadata was inspected without downloading weights. The next dependency is an independently authorized, verified Dory artifact and a runtime proven to support its recurrent architecture and effective loop count. A new matched evaluation would require fresh cases and separate compute authorization.
