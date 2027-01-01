# Single-agent workflow comparison

## Method

Run `python -B tests/solo.py` from the checkout after building the Rust CLI offline. The script creates disposable directories and checks a routine fix, a paused fix with changed code, and a disputed decision. It runs only the fake provider. It checks the fixture behavior, rechecks changed code on resume, validates the decision packet, and checks the synthetic dispatch receipt.

To reproduce the legacy approximation, build the CLI from revision `e8977cb21f45be45e9b742af7ed67d35e66e23b3`, then run the script with `--legacy --bin PATH_TO_LEGACY_AMP --skill PATH_TO_LEGACY_SKILL`. The legacy mode invokes the old task journal for each case. The script reports subprocess counts, files remaining in each fixture, dispatch counts and the skill file hash.

## Initial baseline

The original checkout's debug binary reported version 0.3.0-dev. The run used its local skill file. The binary's exact build revision was not independently established.

| Fixture | Commands | Files remaining | Synthetic dispatches | Live dispatches |
| --- | ---: | ---: | ---: | ---: |
| Routine fix | 4 | 3 | 0 | 0 |
| Interrupted fix | 6 | 4 | 0 | 0 |
| Disputed decision | 4 | 2 | 1 | 0 |

The original skill hash was `de5785102e89b4761bfd1e6a6934f23b43c7b6cb4815463f12d6999abc450e49`.

## Limits

This is a deterministic workflow fixture. It measures the scripted commands and files, including the legacy journal operations. It does not run a host agent, simulate every legacy checkpoint or measure reasoning quality, elapsed user time, actual provider behavior or costs. The same fixture checks run in both modes. The synthetic response is a plumbing check and provides no independent advice.

## Comparison

On 2027-01-01 the Windows MSVC debug build of AMP 0.4.0 passed the same cases. The revised skill SHA-256 was `c53a6b760b6a91578027f55f1606763b7bb426af438af2e0bb9c3bc48f1c2024`.

| Fixture | Commands | Files remaining | Synthetic dispatches | Live dispatches |
| --- | ---: | ---: | ---: | ---: |
| Routine fix | 2 | 2 | 0 | 0 |
| Interrupted fix | 3 | 3 | 0 | 0 |
| Disputed decision | 2 | 1 | 1 | 0 |

The three cases used seven subprocesses in total, down from fourteen. Each directory contained one fewer file because the task journal was absent. The fix cases kept `calc.py` and `check.py`. The interrupted case also kept `recovery.json` and the decision kept only `intent.once`. Fixture setup and direct file edits are excluded from the subprocess counts.

Both versions changed the empty-input branch from `else None` to `else 0`. Both verified zero for an empty list and three for [2, 4]. After the interruption, the fixture read the saved hashes, detected a changed source file, reproduced the failure and verified the repair. The final UTF-8 source with LF endings had SHA-256 `bb8df2b7766dd40fe72e3e7b03b946c7f277add4ace1c3ae80767b9ec9918406` in both runs.

The decision case invoked `validate --review` and `run` with the fake provider. The Windows release build also completed the documented synthetic image example once and rejected marker reuse with zero dispatches. No live provider or other operating system was tested.
