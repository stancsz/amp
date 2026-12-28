# Amp and Evo recovery trial

On December 22, 2026, a scripted consumer avoided one repeated test filter. Four of five cases recovered in each arm. The two cases drawn from past work already had zero repeated mistakes. This small replay cannot establish a change in live agent behavior.

## Matched results

Times in milliseconds include the local Amp process and, when enabled, the Evo lookup. They measure one Windows run of the replay, including process startup. Actual debugging time remains unknown.

| Case | Repeats off → on | Recovered off → on | Replay ms off → on |
|---|---|---|---|
| Four stale links, reconstructed in temporary files | 0 → 0 | Yes → Yes | 108 → 218 |
| Archived path simulation, arm A | 0 → 0 | Yes → Yes | 114 → 216 |
| Controlled exact filter | 1 → 0 | Yes → Yes | 104 → 211 |
| Empty suite with a different cause | 0 → 0 | Yes → Yes | 100 → 217 |
| Missing target, unresolved | 1 → 1 | No → No | 108 → 209 |

The historical link case reconstructs a real archive failure. Four guides pointed to a moved source file. A scan located every reference and the corrected archive passed. No evidence established a wasted retry, so this case checks ordinary recovery without a match. The [archived input](../2026-12-19-recovery/results/path-A.json) is a prior simulation, as described in its [protocol](../2026-12-19-recovery/README.md).

## Method

Count a repeated unsuccessful intervention under the same conditions. A real change to the preconditions permits a retest. Count unresolved cases in both arms. Exclude lesson creation from the timing. The integration test seeds two distinct synthetic recoveries and a checked exception in a disposable project. It freezes that evidence during scoring. No historical score or held-out result feeds the store.

The consumer follows a priority diagnostic before the next fix. In the controlled case it lists tests, observes the qualified name and skips a redundant filter. A different condition keeps the ordinary strategy. This tests retrieval and a scripted response to it. Actual agents may disregard advice or identify the solution unaided. The checker compares supplied observations and depends on the host to verify their origin and independence.

## Reproduce locally

Build Evo with `cargo build --locked --offline` in its checkout. From Amp run `python -B tests/recovery_learning.py ../evo/target/debug/evo.exe` on Windows. Omit the extension on Linux. The [integration suite](../../../tests/recovery_learning.py) runs both arms with the [scorer](../../../tests/recovery_benchmark.py). It leaves live project memory alone.

## Verification record

The working trees were based on Amp `a365c410cc8ffdf3aa26a02877a4d88ee6f5674b` and Evo `10f6b99ab0f440cddc10a5911908d35dff9ff934`. The local Windows worker used Rust 1.95 MSVC. Linux was unverified.

- Amp passed `python -B tests/local_ci.py` and `python -B tests/local_ci.py --schemas`. The [local worker](../../../tests/local_ci.py) lists individual commands in order. The initial `python -X utf8 tests/replay.py` stopped with exit 1 on the four stale links. After correcting the destinations the complete job passed.
- Evo passed `cargo fmt --check`, `cargo clippy --offline --locked --all-targets -- -D warnings`, `cargo test --offline --locked`, `cargo build --locked --offline` and `python -B tests/workflow.py`. An initial `cargo fmt --check` using the broken 1.95.0 toolchain alias exited with -1073741515. The installed 1.95 MSVC alias resolved correctly.
- The paired integration suite passed three tests. No live inference or global hooks were involved.
