# E106: offline E103 input review replay

## Result

The pinned Amp binary validated E103's saved request and provider input PNG
with `validate --review`. It reproduced E103's exact `review_sha256` and the
prepared attachment size `1280×902`. The binary hash, request and PNG hashes,
full command, exit code, and raw stdout are recorded in
`runs/offline-review.json` (`runs/offline-review.json`).
The original E103 review result is identified there by the source
`validation.json` path and its SHA-256
`7d94d403fde008b0f7f990b36d2a7664588d95c652c53ceeadeeb6d52604dab9`.

This verifies that the saved request, profile arguments, and attachment bytes
produce the same local review fingerprint. Validation made zero provider
calls. It does not replay inference, establish answer agreement, or prove
saved/live route parity.
