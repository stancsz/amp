# Dory 4B with and without AMP on ARC

**No demonstrated improvement in this pilot.** Direct Dory resolved 0/5 issues and Dory with AMP resolved 0/5. The paired result was zero AMP wins, zero direct wins and five unresolved ties. With only five issues and no successes, this cannot establish equivalence or tell us how AMP would perform with a different model or budget.

Both arms produced a patch only on pvlib-1154. Both patches applied. Both still failed `pvlib/tests/test_irradiance.py::test_reindl`. The other eight predictions were empty. The clearest design question is why so many attempted actions failed before Dory could make a useful edit.

## Independent grading

A separate Luna Medium QA chat verified the inputs and froze grades without the arm key. Five reference patches resolved their issues and five inert base controls failed as expected. For the eight empty predictions, SWE-bench normally skips execution. QA counted them as unresolved and used inert marker files only to check behavior on unchanged source. The two real patches were evaluated directly.

After QA froze the results, the researcher matched all ten grades to the original runs. Frozen evidence is in `qa-blinded-grades/grades-frozen.json` under the ARC evidence root, SHA-256 `b315480cd589a41dd927f2d5a02cb76ff14da0214a9d627845da1a7133eea6d3`.

## What we tested

We compared Dory 2.0 4B BF16 (four loops) alone and with AMP guidance and its decision interface on the same five SWE-bench development issues. Both arms ran locally on ARC using an Intel Arc Pro B60 and Vulkan. No stronger model supplied solutions. The pilot tests the combined interface under a fixed call cap. It cannot isolate individual AMP instructions or establish performance across repositories.

We alternated which arm went first. Each run had at most 24 calls. All ten reached the budget stop. Five stopped at 23 calls because the next action could require two calls. The researcher matched 235 call reservations to 235 runtime events. QA verified ten unique blinded inputs, their patch hashes, case assignments and image references. QA also reproduced the selection and found no overlap with prior final cohorts or Verified. Five provisional IDs were missing from the exclusion list. All five had been rejected as unavailable, so the omission did not affect this cohort.

AMP used pinned skill excerpts and the local `decide` and `prompt` interfaces. Direct used matching messages without the excerpts. Both selected an action and then requested parameters, with the same tools, 16,384-token context, decoding settings and 1,200-second deadline. All 53 layers were offloaded. GPU busy time was unmeasured, so successes per GPU-hour are unavailable.

## Run costs and behavior

| Metric | Direct | AMP |
|---|---:|---:|
| Model calls | 117 | 118 |
| Rejections or tool errors | 28 | 50 |
| Repeated successful actions | 6 | 4 |
| Successful actions immediately after an error | 11 | 10 |
| Finish attempts | 0 | 0 |
| Nonempty patches | 1 | 1 |
| Prompt tokens | 240,664 | 272,405 |
| Completion tokens | 32,175 | 32,304 |
| Elapsed minutes | 84.67 | 86.03 |

AMP used 13.2% more prompt tokens and 1.6% more wall time, including setup and cleanup. Neither arm recorded a valid finish attempt, so there was no opportunity to measure a false completion rate. A successful action means the tool returned without an error. Repeats count identical successful actions within a run. Immediate recovery counts do not show whether the issue was fixed. Calls include model decisions, so they should not be used as an action denominator.

| Case | Arm | Calls | Rejections or errors | Repeats | Recovery | Tokens in/out | Seconds | Patch |
|---|---|---:|---:|---:|---:|---:|---:|---|
| pydicom-863 | Direct | 23 | 12 | 0 | 0 | 49576/6145 | 858.926 | No |
| pydicom-863 | AMP | 24 | 13 | 0 | 0 | 73816/6451 | 978.517 | No |
| pvlib-1224 | Direct | 23 | 5 | 0 | 4 | 49389/6314 | 1078.659 | No |
| pvlib-1224 | AMP | 23 | 13 | 0 | 0 | 37770/6176 | 949.672 | No |
| pvlib-1395 | Direct | 23 | 6 | 2 | 3 | 43214/6204 | 961.841 | No |
| pvlib-1395 | AMP | 23 | 4 | 3 | 4 | 60376/6278 | 1036.750 | No |
| pvlib-1154 | Direct | 24 | 2 | 2 | 2 | 54239/6906 | 1105.272 | Yes |
| pvlib-1154 | AMP | 24 | 8 | 1 | 4 | 60008/6898 | 1186.502 | Yes |
| sqlfluff-905 | Direct | 24 | 3 | 2 | 2 | 44246/6606 | 1075.386 | No |
| sqlfluff-905 | AMP | 24 | 12 | 0 | 2 | 40435/6501 | 1010.342 | No |

The researcher verified 235 transport hashes and a 645-file inventory. See `process-summary-001/{process.json,aggregate.json,inventory.json,transport-check.json}` under the evidence root.

## What to test next

1. **Check whether the action schema allows preventable mistakes.** QA reproduced a parser rejection with syntactically valid JSON whose operation differed from the selected action. The shared schema allows that mismatch. AMP recorded more errors in four pairs, with 17 of the 22 excess errors on SQLFluff-905 and pvlib-1224. The logs combine parser rejections and tool failures and lack raw direct responses. They cannot identify the cause.
2. **Check whether extra context crowds out useful work.** AMP consumed 31,741 extra input tokens overall. This explanation is weaker because AMP used fewer input tokens on both issues with the biggest error increases.

The [parameter replay](../2026-12-31-arc-dory-schema/README.md) tested the schema change on fixed prompts. The proposed full workflow comparison remains open. Keep AMP enabled in both arms and vary only whether the schema binds `op` to the chosen action. Match model, issue, order counterbalancing and call caps. Log selected and returned operations plus sanitized rejection categories in both arms. Compare mismatches per attempted action first, then valid edits and independently resolved issues. If mismatches are rare in the original arm, deprioritize this change.

## Evidence on AI Lab (ARC)

- The pilot scripts are under `docs/research/2026-12-31-dory-amp-pilot/` on ARC. Its `paired-results-001/` folder contains reproduction instructions and `paired-results.json`.
- The lab evidence directory is `arc-dory-4b-20261231/`. See `frozen/selection.json`, `runtime-owner/config.json` and `qa-blinded/manifest.json`.
- Model SHA-256 is `9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17`.

## Separate checkout validation

On Windows at local commit `a365c41`, `python -B tests/local_ci.py` used Rust 1.95.0 MSVC and a fresh offline Cargo home. `cargo fmt --check` passed. `cargo clippy --locked --offline --all-targets -- -D warnings` exited 101 because `vendor/cc/src/target/llvm.rs` was missing. The worker stopped at that failure. Cargo tests, archive checks and Linux CI remain unverified.
