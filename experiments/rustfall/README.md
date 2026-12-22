# Rustfall and Orbit experiment archive

[Paired evaluation](../README.md) · [Research guide](../../docs/RESEARCH.md)

In [the first trial](FINDINGS.md), a local model pointed inside a blue rectangle but described controls that were absent. [The next 100 synthetic cases](experiment-002-2026-12-20/README.md) exposed a harder problem. The model proposed an action on every destructive or ambiguous case. No desktop input was executed.

This index collects the reports cited by AMP. Experiment numbers follow the original lab sequence. The commands describe the prototypes used at the time. Paths shown as code identify local artifacts that are outside this public collection.

## How much did the test machine affect timing?

Compare the power traces and quiet replays before interpreting differences in model speed. The smoke tests record single runs.

- [008 · fresh guarded 4B run](experiment-008-2026-12-20-fresh-matched-power/README.md)
- [009 · 30-second guarded matched local replay](experiment-009-2026-12-20-quiet-matched-replay/README.md)
- [010 · dry-run preview overhead](experiment-010-2026-12-20-preview-overhead/README.md)
- [011 · combined Luna/Rustfall demo smoke](experiment-011-2026-12-20-singlepass-smoke/README.md)
- [012 · runtime model/context record smoke](experiment-012-2026-12-20-runtime-context-smoke/README.md)
- [013 · 4B runtime-context smoke](experiment-013-2026-12-20-runtime-context-4b-smoke/README.md)
- [014 · quiet first-20 matched repeat](experiment-014-2026-12-20-quiet-repeat/README.md)
- [015 · balanced matched repeat](experiment-015-2026-12-20-balanced-repeat/README.md)

## Which actions needed review?

The holdouts test a proposed safety check on fresh screens. The later reports examine recovery and how much the model could infer from a description.

- [016 · fresh safety-gate holdout](experiment-016-2026-12-20-safety-holdout/README.md)
- [017 · gate-v2 fresh holdout](experiment-017-2026-12-20-gate-v2-holdout/README.md)
- [018 · gate-v2 transfer to a workboard UI](experiment-018-2026-12-20-gate-v2-independent-ui/README.md)
- [019 · Luna demo recovery smoke](experiment-019-2026-12-20-luna-demo-recovery-smoke/README.md)
- [020 · prompt and model development smoke](experiment-020-2026-12-20-prompt-model-development/README.md)
- [021 · description-only boundary smoke](experiment-021-2026-12-20-description-only-boundary/README.md)

## What changed when the planner changed?

These studies move from saved frames to matched tasks. Check the task set, retry policy and billing assumptions in each report before comparing totals.

- [022 · Freefall saved-frame adapter pilot](experiment-022-2026-12-20-freefall-saved-frame-adapter/README.md)
- [023 · Freefall and Rustfall multi-screen pilot](experiment-023-2026-12-20-freefall-rust-multiscreen-pilot/README.md)
- [024 · description-only boundary on the multi-screen pilot](experiment-024-2026-12-20-description-boundary-multiscreen-pilot/README.md)
- [025 · independent Freefall/Rustfall holdout](experiment-025-2026-12-20-independent-freefall-rust-holdout/README.md)
- [026 · Luna through amp into the Rustfall preview](experiment-026-2026-12-20-luna-plan-adapter/README.md)
- [027 · Qwen through amp into the Rustfall preview](experiment-027-2026-12-20-amp-qwen-matched-smoke/README.md)
- [028 · Luna and local Qwen through Amp Up](experiment-028-2026-12-20-luna-amp-up-balanced-pilot/README.md)
- [029 · Luna Amp Up fresh-task pilot](experiment-029-2026-12-20-luna-amp-up-fresh-pilot/README.md)
- [030 · Luna Amp Up billing-dashboard pilot](experiment-030-2026-12-20-luna-amp-up-billing-ui/README.md)

## When should a new frame trigger another call?

The Orbit studies follow a change detector from synthetic frames to captured windows. A skipped request counts as a saving only if the relevant transition was still detected.

- [031 · Rust saved-frame change gate](experiment-031-2026-12-20-rust-frame-change-gate/README.md)
- [032 · bounded Orbit watch loop](experiment-032-2026-12-20-orbit-change-gated-watch/README.md)
- [033 · Orbit watch capture stays live during inference](experiment-033-2026-12-20-orbit-async-watch/README.md)
- [034 · Orbit change gate through Amp Up and Luna](experiment-034-2026-12-20-orbit-amp-watch-replay/README.md)
- [035 · annotated Orbit billing transition](experiment-035-2026-12-20-orbit-annotated-billing-transition/README.md)
- [036 · fixed-threshold project-tracker holdout](experiment-036-2026-12-20-orbit-project-status-holdout/README.md)
- [037 · Orbit gate on a browser-rendered support UI](experiment-037-2026-12-20-orbit-local-support-ui/README.md)
- [038 · target-window capture](experiment-038-2026-12-20-orbit-window-client-capture/README.md)
- [039 · matched replay on target-window captures](experiment-039-2026-12-20-orbit-wgc-current-astra-replay/README.md)
- [040 · target-window transfer to project tracker](experiment-040-2026-12-20-orbit-wgc-project-tracker-transfer/README.md)
- [041 · Astra replay on the project tracker](experiment-041-2026-12-20-orbit-wgc-astra-tracker-replay/README.md)
