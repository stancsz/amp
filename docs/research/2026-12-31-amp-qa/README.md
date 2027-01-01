# AMP offline checks

The independent review below applies to the original working tree. Integration onto main at 5e4b08c was checked separately on Windows and has no separate independent sign-off.

Baseline 3a0a8e20c9f6248352e7a70c3aec6d958ae4abd5 with docs/QA.md SHA256 6032C587179D73BAD12091BD42A221627D15580766D9A178CAA6826CE498DE04. Freeze all 12 items in ../../archive/2026-12-31-luna-performance.md and prompts, artifacts, controls and Python grader in ../../archive/2026-12-31-luna-delivery/recheck at this revision. Original result by check (all pass, exit 0) in baseline.csv.

Before any authorized comparison seal one unseen scoped configuration, irregular data and code regression task each, plus three distinct confirmations. Record input, prompt, checkout, tool and grader hashes first. Identical clean local tools, instructions and per-task ceilings of 600 seconds and USD 5 total across models and retries per arm. No spending authorized. Rotate A/B/C/D order, omit prohibited arms. Blind grader compares exact expected values, permitted paths, unchanged consumers and regression controls derived before editing. Count timeouts and failures. No credit for completion labels.

## Local results by [QA row](../../QA.md)

Windows PowerShell, base above plus working tree. Rust 1.95 stable-x86_64-pc-windows-msvc, fresh temporary CARGO_HOME, CARGO_NET_OFFLINE=true. cargo fmt --check and cargo build --locked --offline --features live,openrouter --bin amp exited 0. Binary SHA256 472B023E4E444E4535A3D4A9E3A178941BBB964078F819295FF029593F712203. Initial skill digest 19f02c5089bf98852681967366a1e4c53ad19a6f9709f57b339b1806a283f9a2. After QA fixes checkout, temporary install and upgrade matched 513e4f889e31a92a2035da1fffc07610dd1c94f040fc0307bf19b40a8cfffee5.

Run linked scripts from the repository root with python -B. Set AMP_BIN to the absolute target/debug/amp.exe path for the CLI fixtures. Pass target/debug/amp.exe as the argument to tiers and parity. All listed final fixture runs exited 0. These are author checks. Outstanding cases remain open in the checklist.

| Step | Fixture | Expected and observed |
|---|---|---|
| Before | [replay.py](../../archive/2026-12-31-luna-delivery/recheck/replay.py), [frozen results](baseline.csv) | Archived artifacts reproduced 6 + 2 + 22 passes for each historical set. No new model runs. |
| 1 | [stale_turn](../../../tests/stale_turn.py), [luna_focus](../../../tests/luna_focus.py) | Confirmed stale records warn once. Child, abort, resume, completed successor and lagging transcript controls passed. Simulated logging failure returned context without a permission decision. A hook alone cannot prove zero stale writes outside the host. |
| 2 | [execution](../../../tests/execution.py), [install](../../../tests/install.py), [parity](../../../tests/parity.py) | Rejected a competing sequence, changed grant and wrong release. Resume preserved failure. Mid-run drift left an invalid record. Checkout, temporary installation and upgrade matched the digest above and passed the same [delivery](../../../tests/local_batch.py) and stale cases. Restore passed. |
| 3 | [execution](../../../tests/execution.py) | Frozen stage override kept global and prod unchanged. Rejected global change, exits [7, 0] and post-test drift. Reopened journal accepted the correct artifact after fresh checks. |
| 4 | [routing](../../../tests/routing.py), [review](../../../tests/review.py), [tiers](../../../tests/tiers.py) | Before changes, synthetic key still selected Codex on both tiers. Now absent selects Codex, valid selects API, malformed fails and pins win. Changed revision, key or route, missing authorization and unbound review sent zero. One request per authorized loopback attempt. |
| 4 callers | [consult](../../../tests/consult.py), [checkpoint](../../../tests/checkpoint_policy_tests.py), [release](../../../tests/astra_release.py) | 14 consultation tests, 7 policy cases and 8 negative plus 5 positive release cases passed. The loopback transport is OpenAI-compatible. Native Codex and fixed API transport parity, timeout and disabled-feature combinations across every caller remain unverified. |
| 5 | [execution](../../../tests/execution.py), [tiers](../../../tests/tiers.py), [host contract](../../../skills/amp/references/host.md) | Held unguided breakdown, method, recovery, disputed acceptance and global edits. Changed instructions, evidence and scope required current authority. Duplicate effects suppressed. Wrong served model, unavailable advisor, exhausted allowance and stop held. Real CLI and loopback consumed two attempts including a 429 with no retry. Reads remained available after advisor failure. |
| 6 · 01, 05–07, 09 | [execution](../../../tests/execution.py), [verification_loop](../../../tests/verification_loop.py) | Four risks, invalid fields and paths, ordered stop, renamed recovery and passing retest passed. Exit 5 survived trailing 0 and truncation. Measured fixture segment before additional negative cases had 13 accepted, 13 executed, 9 verified, 1 expected reproduction, 3 failures, 3 rejections, 0 repeats and 0 flagged missed, late or unnecessary calls. First start 38 ms from journal load in one run. This excludes agent startup. |
| 6 · 02 | [default](../../../setup/AGENTS.md), python -B ../agents-md/tests/test_managed_sync.py | Four temporary-home tests passed including repeat sync and preservation of personal text, hooks and trust. Actual activation with both defaults remains untested. |
| 6 · 08, 11 | [luna_focus](../../../tests/luna_focus.py), [execution](../../../tests/execution.py) | Checked note versions, stop and changed evidence. Lesson filter rejected duplicate support, reused counterexample, failed control and missing approval. Unrelated scope returned empty. No external Evo changes. |
| 6 · 12 | [execution](../../../tests/execution.py), [source](../../archive/2026-12-31-luna-delivery/recheck/results.csv) | Imported all 14 archived observations into a temporary CLI journal and recomputed the two three-task totals below offline. No background service. Original event streams, per-model costs and missing measurements remain unknown. |

| Historical run IDs | Checks | Seconds | Total tokens | Uncached input | Actions |
|---|---:|---:|---:|---:|---:|
| abo cbo jbo | 30/30 | 219.358 | 981641 | 77858 | 29 |
| aen cen jen | 30/30 | 146.316 | 506690 | 37553 | 20 |

## Failures and release limits

- cargo build --locked --offline --bin amp initially failed (shell exit 1) on missing vendored cc files. Restored nine ignored files under cc, cc-1.16.0 and thiserror from parent revision or local cache after checksum verification. Local rebuild passed. A clean checkout remains unverified.
- Initial python -B tests/stale_turn.py and python -B tests/luna_focus.py failed (exit 1) on identity expectations. Separated unknown identity from confirmed stale generations. Both passed on replay.
- python -B tests/tiers.py target/debug/amp.exe failed (exit 1) with a non-Astra strong fixture. Corrected the served model. python -B tests/consult.py failed (exit 1, validation exit 4, openai_api_key_required) with inherited routing. Isolated the temporary Codex fixture. Both passed on replay.
- No full Windows or Ubuntu matrix, one-factor model replay, global install or live comparison. Direct shells, external tools, manual edits and unregistered or text-only decisions are outside the embedded host. Mandatory decision coverage depends on the trusted registry. No claim of production enforcement or zero violations outside these fixtures.
- A, B, C and D each had zero new trials. Paired outcomes, gains, cost and the quality/token target are unknown. Keep rollout pending independent checks, activation comparison and separately authorized unseen trials.
- python -B tests/tiers.py target/debug/amp.exe live,openrouter exited 0. Both tiers reported enabled Codex, OpenAI API, OpenRouter and compatible routes. git diff --check exited 0.

## Independent QA

- Review 01a2cead-e803-71b3-bcd7-5c83330d9a80 failed. Added regressions to python -B tests/execution.py (exit 1 before fixes, 0 after). Two failed independent checks across turns now hold the next fix without Astra despite an intervening successful action. Passing the independent retest clears the hold. Changing another argument on correction is rejected, removing only the extra field succeeds and malformed reads stop after one correction.
- python -B tests/tiers.py target/debug/amp.exe and python -B tests/parity.py target/debug/amp.exe exited 0 after fixes.
- Exposed the four restored vendor/cc/src/target Rust files to Git. Their checksums matched and all locked vendor files were present in tracked or visible paths. The other five restored files belong to unused versions.
- [QA thread](codex://threads/01a2ce63-a08b-7642-ad9c-2ced6bf650c9) re-review 01a2ceb1-cf56-7af1-afb4-4ba8cecd7e7b passed local implementation. QA confirmed both fixes, execution and parity exit 0, both historical baselines 30/30 and four checksum-valid untracked vendor sources. Clean checkout, full CI, native providers, global activation and live comparisons remain unverified.
