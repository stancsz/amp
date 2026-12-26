# Runtime provenance correction

Reviewed 2026-12-25 UTC. The original runtime analysis attributed explicit reasoning flags to the pilot. The timestamped launch records show those flags belonged to a later template-only probe, after the measured runs. The original file is preserved as [runtime-analysis-original.json](runtime-analysis-original.json). The corrected [runtime analysis](runtime-analysis.json) retains all original telemetry aggregates.

## Launch evidence

The local rollout contains the following line references. The private evidence index identifies the rollout for authorized inspection. Times are UTC.

| Run | Launch | Startup output | Execution |
| --- | --- | --- | --- |
| Pilot | 14:31:14, line 6785 | 14:31:44, line 6804 | 14:31:53, line 6815 |
| Confirmation | 15:12:28, line 7436 | 15:12:56, line 7453 | 15:13:00, line 7457 |

Both commands requested the pinned 3e4cb141… GGUF, CUDA build, 99 GPU layers, context 8192 and Jinja on loopback port 18080. The pilot startup output names the GGUF. Both startup outputs report four slots, context 8192 and unified KV enabled. Confirmation startup output does not independently identify the model file. The later explicit-reasoning probe appears at line 7730, 15:38:44 UTC. It was not the pilot launch.

The recorded startup output does not establish the actual offloaded layer count, CUDA device selection, flash attention status or KV cache placement. The requested layer count is not an observed count. Older server log files naming 9cbc59e3… are not evidence for these runs. One explicitly reports no usable GPU. Neither log is used to reconstruct the measured runs.

## Request route and timing

The experimental AMP build was configured to route Dory through loopback port 11435. The frozen [transport](../2026-12-25-dory-issue-repair/transport.py) accepts /api/chat and forwards to /v1/chat/completions on port 18080 with thinking enabled and a 256-token reasoning budget. The adapter logs contain 55 pilot and 360 confirmation successful timing/usage rows. They do not independently attest GPU placement or server binary identity per call. The protocol records binary and model hashes, while the launch record provides command evidence.

A separate local template-only probe of both flag sets produced identical rendered prompts for a synthetic system/user exchange and a history control. The model reported no preserve-reasoning support. This probe performed no inference. It cannot reproduce historical GPU execution. The observed means of 8636.7 and 2133.8 ms remain unexplained. Similar token counts do not establish equivalent runtime conditions or explain the quality difference.
