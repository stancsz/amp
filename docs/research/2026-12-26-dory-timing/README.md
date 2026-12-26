# Dory local timing test

One request used the previously failed SWE-bench prompt with a scoped AMP build
allowing a 1,200-second deadline. No full study cases were run or graded.

## Results

The Linux CUDA container completed the request in 9.78 seconds. The server
reported 975 prompt tokens in 1.435 seconds (679.45 tokens/s) and 293 generated
tokens in 8.206 seconds (35.58 tokens/s). The RTX 5070 Ti had 53/53 layers
offloaded. GPU telemetry captured utilization and power samples, including
one 92% utilization sample.

The earlier Windows run timed out at 115 seconds. Its initial checkpoint
reported 73 tokens in 31 seconds. These measurements differ in runtime and
platform, so they do not isolate the cause of the earlier slowdown. The
Windows CUDA context also failed in independent initialization probes during
this test. No kernel trace or CPU profiler was captured.

## Evidence and boundaries

Local evidence is under `~/.codex/private-evidence/2026-12-27-swebench-ablation/timing-test-linux-001`.
The directory contains the request status, server timings, GPU samples, runtime
hashes, startup log and container cleanup receipt. The owned container was
stopped. The Linux build and source copy remain on `D:/amp-dory-timing-20261226`
for reuse. The Docker build image remains local.

The full 30-pair study has not run. This single timing test does not establish
repair quality or AMP contribution. The scoped deadline is local to the
research build and leaves the installed AMP limit unchanged.
