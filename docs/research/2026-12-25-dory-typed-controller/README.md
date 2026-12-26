# Typed controller development comparison

The controller validates tool arguments against the public BFCL schemas before execution. It also permits optional references to observed scalar results. Existing history flags repeated calls and leaves them available for valid repetitions. Both arms use the same controller and action limits.

The [comparison](comparison.json) replays the same five development cases used by the baseline. Dory solved 3/5 in both runs. AMP calls rose from 53 to 57, elapsed time from 421.5 to 458.0 seconds, and repeated tool calls from one to two. Luna rose from 4/5 to 5/5, with 56 to 55 calls and 113.6 to 106.6 seconds. Neither arm triggered a type rejection. Dory used no observation references and Luna used one.

This small development comparison does not support Dory parity or establish a general effect. The 113 reserved BFCL confirmation cases remain untouched. Raw traces and per-call receipts are private. The harness uses the pinned BFCL checkout and baseline from the preceding study.

Run the focused offline tests with `python -B docs/research/2026-12-25-dory-typed-controller/test_typed_controller.py`. Replay with `compare.py --root <bfcl-checkout> --baseline <private-baseline> --alternate <private-typed-trace>`. The Windows offline CI and archive checks passed.
