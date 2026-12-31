# Binding Dory 4B to the selected AMP operation on ARC

**The original parser accepted 7/12 requests with the shared schema and 12/12 with the selected operation fixed.** Five pairs improved and seven passed both ways. All five shared-schema rejections returned a different operation. This makes the parameter request a promising place to improve the pilot controller. The experiment did not measure whether Dory fixed more issues.

| Selected operation | Shared schema accepted | Selected operation only |
|---|---:|---:|
| List | 3/4 | 4/4 |
| Read | 1/4 | 4/4 |
| Search | 2/2 | 2/2 |
| Replace | 1/2 | 2/2 |

Both arms returned 12 JSON objects and 12 normal stops. Required fields for the selected operation had the expected types in 10/12 shared responses and 12/12 constrained responses. Field problems overlap with operation mismatches. The original parser checks operation equality and lexical path rules. A passing response can still name a missing file, supply an ineffective edit or fail during execution.

## Original evidence

The [previous pilot](../2026-12-31-arc-dory-4b/README.md) recorded 50 errors in the AMP arm. Independent QA and the researcher traced 118 model calls to 66 decisions and 52 parameter requests. Of 66 decisions, 14 failed before parameter generation. Of 52 attempted actions, 36 failed and 16 completed without error.

| Stage | Count | Interpretation |
|---|---:|---|
| No valid decision | 14 | No parameter request followed. A parameter schema cannot fix this stage. |
| Parameter or validation `ValueError` | 33 | An operation mismatch, an invalid path or another validation failure can produce this class. |
| Tool exceptions | 3 | Two subprocess failures and one missing file. |

The 16 successful actions matched their selected operation. The logs retained 17 matching actions including one failed list, and omitted 35 returned actions, so **between 0 and 33** of the original errors could have been mismatches. No JSON decoding exception was recorded. The local proxy sent a JSON schema requiring only `op` and permitting all seven operations. The system message requested plain text. The model's task requested JSON. This conflict is a hypothesis about behavior, not a measured cause.

## Matched replay design

Use the 52 reconstructed AMP parameter requests as the sampling frame. Select both search requests and both replace requests plus the four lowest original request hashes each for list and read. This deliberately overweights rare operations. Neither the original outcomes nor the issue solutions determine selection.

Hold the original messages and decoding settings fixed within pairs, use a shared seed per pair and alternate order. Compare the original operation enum with an enum containing only the selected operation. Do not run generated tools. Count operation mismatches and check parameter validity separately. This tests parameter generation on existing contexts. It cannot measure issue resolution, downstream recovery or performance on unseen issues.

The pilot proxy forwarded the schema in `response_format`. The replay sent reconstructed requests directly to the local endpoint, bypassing AMP dispatch. Dory 2.0 4B BF16 used four loops and all 53 layers on the Intel Arc Pro B60 via Vulkan. Each arm consumed 27,606 prompt tokens. Shared and constrained generation used 3,544 and 3,669 completion tokens respectively, taking 461.3 and 476.4 summed seconds. Prompt caching and one seed per input limit timing comparisons.

## Offline controls

Prerecorded controls (`docs/research/2026-12-31-dory-schema-audit/offline_control.py`) used the pilot parser and tool helpers on temporary files with zero model calls. Both paths accepted a valid read. When a list was supplied for a selected read, the shared schema allowed it and the controller rejected it. The single-operation schema predicate blocked it before the controller.

Both paths reported a missing file, then read `sample.txt`, replaced `before` with `marker`, reopened the file and verified the saved content on disk. The script supplied the recovery sequence. These results (`docs/research/2026-12-31-dory-schema-audit/offline-control.json`) establish that the scripted actions work through both paths. Dory's ability to choose that sequence remains unknown.

## Independent verification and evidence

ARC QA verified the final selection, reconstructed the paired request hashes and checked 51 receipt hashes. All 24 reservations completed. The owned server and listener were absent afterward. QA checked the recorded classifications and independently reproduced the offline controls. Raw generations and wire captures were unavailable for independent reclassification. The controls used a local schema predicate and did not test container behavior or backend enforcement.

- ARC audit (`docs/research/2026-12-31-dory-schema-audit/README.md`) and summary (`arc-dory-schema-20261231-003/summary.json`) are local to the lab machine. Earlier freezes 001 and 002 stopped before inference.
- Freeze SHA-256 `bc524fe79e1894f91a3c128d3975c84862b48f4a53df4beac33de40b8e86a02b`
- Summary SHA-256 `cdac07f33e4c1c9aabd4e073d919520dd6307e95f32ae27f11c393e60a6a6f24`

## Decision

Keep the existing controller checks. Test selected-operation binding in a future matched live workflow and measure successful edits and verified completion. The 24-call budget went entirely to the parameter replay. No live workflow or repair rerun took place. Production behavior is unchanged.

## Separate checkout checks

On Windows at `a365c41`, `python -B tests/local_ci.py` used Rust 1.95.0 MSVC with a fresh offline Cargo home. `cargo fmt --check` passed. `cargo clippy --locked --offline --all-targets -- -D warnings` exited 101 because `vendor/cc/src/target/apple.rs` was missing. The worker stopped there. Cargo tests, archive checks and Linux jobs remain unverified.
