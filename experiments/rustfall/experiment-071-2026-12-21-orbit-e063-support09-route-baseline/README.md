# Experiment 071: E063 support-09 route baseline audit

## Purpose and method

This is an offline audit of the preserved E063 `support-09` artifacts. This audit made no inference or provider call and launched no app or task rerun. E063's capture-only preflight attempt 006 validated across all 30 frozen cases with zero provider dispatches; the separately preserved live `support-09` run includes the four calls reported below. The case is a generated Support Desk screen watched through Orbit's E063 Windows target-window gate, with one initial and one changed observation per model.

The frozen task is to identify support case **CS-8164** and report its visible status. Expected states are **RESOLVED** initially and **OPEN** after the synthetic screen transition. The transition was scheduled 450 ms after the initial frame; recorded delays were 453 ms for Astra and 453 ms for Luna.

## Audited result

| Arm | Correct states | Calls | Receipt p50 / p95 | Estimated Standard credits | API-list equivalent, not billed |
| --- | ---: | ---: | ---: | ---: | ---: |
| GPT-6 Luna | 2 / 2 | 2 | 1.781 / 2.023 s | 0.009195 | $0.0003678 |
| GPT-6.3 Astra | 2 / 2 | 2 | 2.560 / 2.615 s | 0.7356 | $0.029424 |

Each arm captured 8 frames and triggered on frames 1 and 3. Both calls per arm completed, with no parse errors, queue drops, coalesced triggers, or executed actions. Neither model proposed actions. The queue had capacity 2 and used `drop-new`. Receipt-confirmed USD and subscription units are null, so credit and API figures are rate estimates, not observed charges.

Both models returned `{"record_id":"CS-8164","status":"RESOLVED"}` for the initial frame and `{"record_id":"CS-8164","status":"OPEN"}` for the changed frame. The independent E063 analysis marks all four state checks passed and confirms the live images match the corresponding preflight images. The paired preflight frame hashes are:

- Initial: `0af1e7a006e8c86a1d958b76889c3c5fd4f02fcf733bfd225f13420ca1260986`
- Changed: `5b7edc1ceb0b70468596f3a39631a4725bd1a297574dab210a7cb92b8b25b7ab`

## Source and integrity references

All paths below are relative to this experiment folder. SHA-256 values identify the preserved source artifacts used for this audit.

| Source | SHA-256 / recorded value |
| --- | --- |
| Frozen case catalog (`../experiment-063-2026-12-21-orbit-live-30-task-holdout/frozen-cases.json`) | `6942ff8f88c5d883b080991e3a1dbe8c72d0796611ee1cc2ee3c6eaccd480505` |
| Frozen protocol (`../experiment-063-2026-12-21-orbit-live-30-task-holdout/frozen-protocol.json`) | `6db19c314a50663c6b5aa110bb6da4a5ebb97c913f1cfc70f22040e6484f10aa` |
| Validated preflight attempt 006 manifest (`../experiment-063-2026-12-21-orbit-live-30-task-holdout/runs/preflight-attempt-006/manifest.json`) | `533dffe60c3b74240a32fa2161340cb6b58a724a357d7ee0f01ae851de498ada` |
| Live support-09 harness manifest (`../experiment-063-2026-12-21-orbit-live-30-task-holdout/runs/dispatch/support-09/harness-manifest.json`) | `1b5a99120fc08990c48f5f7db334154bd2a2d1bf3b1b9d0e488c78cb8ae17359` |
| E063 independent analysis (`../experiment-063-2026-12-21-orbit-live-30-task-holdout/runs/analysis.json`) | `30622cb1c90937ce171d16b0a09de56a86ca5850f88b47b5e56d7d0e8c1056ef` |
| Driver binary hash pinned by the frozen protocol and harness | `61c108194c2424c0ba8a24db601bcda7d13e912f1b468a17dc1a7d24cb291740` |

The frozen case catalog itself is covered by the protocol's recorded catalog hash. The preflight manifest records hashes for all three fixture sources: `support-desk.html` `1eff9b5dd12ccb39d5d445df7d8a6895657ede87598b9695d7b2a32fcd36182e`, `project-board.html` `6ed47886231f5242225ae05ee0a6a29c5552036a77bb59f89968c66af0ea8c9f`, and `release-monitor.html` `c357566330438d41c546b0503f94b701ba45a0716edfab1502176cdaf6969de8`.

## Scope limits

This one case is a useful Orbit baseline for synthetic live observation, change gating, and exact status verification. It does not test saved-screen replay as a route comparison, native Rust UI actions, bounded action autonomy, real applications, or general reliability. It uses the E063 Amp Up/Codex subscription route. **Skydive and Freefall arms were not run.** The two inference arms and four calls belong to one synthetic workflow and do not establish stable latency, quality, or route cost.
