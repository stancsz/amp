# Orbit + Amp + Luna research handoff

## Decision in one paragraph

The integration is technically viable: Orbit’s Rust watcher and the standalone Amp Up adapter now share a validated one-shot dispatch and receipt boundary, and a synthetic Chrome watch returned correct Luna observations for two visible states without sending UI input or executing actions. The evidence does not yet show a cheaper or faster Skydive/Freefall replacement. The Luna receipts contain no confirmed USD or subscription units, the watcher result is one synthetic two-state workflow, and the frozen full-image identity check failed at the Chrome titlebar. Treat this as a working integration milestone, not a product or economics result.

## Naming and roles

- **Orbit** is the Rust driver and product identity.
- **Amp Up** is the reviewed adapter/dispatch boundary used by Orbit and the PowerShell wrapper.
- **Luna** is the Codex-served model route used in the latest watcher experiment.
- Historical evidence remains in `experiments/rustfall/`; those paths were retained when Rustfall was renamed.

## What is implemented and verified

Experiment E068 puts validation, one-shot dispatch, receipt verification, and evidence writes in a Rust boundary shared by `amp-watch-window` and `orbit amp-up-once`. `amp-up.ps1` delegates live and validate-only requests to Orbit; saved response replay stays offline. The boundary preserves request/image, validation, raw response as both `.stdout` and `.json`, receipt, dispatch marker, adapter result, and action-free preview.

The independent fake audit passed: validate-only made no dispatch marker or receipt; the fresh fake run reconciled one synthetic receipt and matching request/image copies, with zero actions. Its 51 ms process and 36 ms receipt times are harness overhead, not inference performance. The single E068 Luna wrapper smoke completed on `gpt-6.3-astra`: 424 input and 54 output tokens, 3.595 s to first text, 4.176 s receipt time, and 4.195 s Amp process wall. Confirmed USD and subscription units were null. See the [E068 report](../../../experiments/rustfall/experiment-068-2026-12-21-orbit-shared-amp-up-boundary/README.md), fake audit (`../../../experiments/rustfall/experiment-068-2026-12-21-orbit-shared-amp-up-boundary/analysis.json`), and Luna audit (`../../../experiments/rustfall/experiment-068-2026-12-21-orbit-shared-amp-up-boundary/luna-analysis.json`).

## E069 live watcher result

The synthetic Chrome ticket `E069-LOCAL-044` changed from Pending review to Resolved after eight seconds. The watcher used a 250 ms interval, latest-state queue, 28-frame cap, stop-after-two-dispatches, and no UI input. The live run captured 15 of 28 frames and completed two non-synthetic `gpt-6-luna` receipts matching those states. It recorded zero attempt errors, noncompleted results, dropped/coalesced/undispatched triggers, proposed actions, or executed actions.

| Measure | Observed |
| --- | ---: |
| Receipt latency, two calls | 2.533 s; 2.704 s |
| First text, two calls | 1.250 s; 1.373 s |
| Amp attempt process wall, two calls | 3.874 s; 4.030 s |
| Watcher elapsed to stop after second dispatch | 8.385 s |
| Outer runner wall, including startup | 17.514 s |
| Tokens across both calls | 3,230 input; 38 output |
| Confirmed USD / subscription usage | null / null |

These are observed timings for one synthetic workflow, not a stable speed estimate. Receipt time excludes some Orbit/Amp work; watcher elapsed includes waiting for the second state and queue wait. The outer runner wall also includes browser startup. No cash price or subscription cost can be inferred from the receipts.

### Acceptance gap

The frozen protocol required each live trigger PNG to be byte-identical to its matching preflight PNG. Both pairs had matching dimensions (1460×1029), and the recorded pixel-difference bounds were `[0,2,1460,45]`, confined to the Chrome titlebar; page pixels below y=45 matched. The full PNG hashes therefore differed and the strict acceptance criterion failed. The two returned observations were correct, but this does not count as a complete protocol pass. Do not repeat either dispatched RunId.

The first capture preflight was blank; the second showed both states and made no provider call, but its runner raised during late Playwright cleanup. That runner was patched. The live run then exited successfully and reported zero profile-owned Chrome processes after cleanup. A stale synthetic profile directory remains because recursive deletion was blocked by the local safety policy; no Chrome process remains for it.

See the [E069 experiment record](../../../experiments/rustfall/experiment-069-2026-12-21-orbit-shared-live-watch-luna/README.md), attempt history (`../../../experiments/rustfall/experiment-069-2026-12-21-orbit-shared-live-watch-luna/runner-attempts.json`), run metadata (`../../../experiments/rustfall/experiment-069-2026-12-21-orbit-shared-live-watch-luna/runs/live-luna-001.meta.json`), summary (`../../../experiments/rustfall/experiment-069-2026-12-21-orbit-shared-live-watch-luna/runs/live-luna-001/summary.json`), and event receipts (`../../../experiments/rustfall/experiment-069-2026-12-21-orbit-shared-live-watch-luna/runs/live-luna-001/amp-events.jsonl`).

## Earlier project evidence for speed and cost

E062 ran four small synthetic two-state workflows through Luna and Astra. Median watcher-start-to-final-state latency was 3.811 s for Luna and 9.648 s for Astra (n=2 workflows per model). The corresponding API-list equivalents were $0.00035385 and $0.030088 per workflow. E063 expanded this to 30 paired synthetic workflows: both models passed 29/30; Luna's watcher-start-to-final-state latency was 3.890 s p50 / 4.810 s p95, with a $0.00037433 API-list equivalent per successful workflow. Receipts did not return billed USD or subscription units. These data support an early signal that Luna is faster and has a lower token-rate equivalent than Astra on these synthetic observation tasks; they do not establish actual subscription savings or arbitrary task parity.

The earlier cost cross-check in E059 repriced 24 Luna receipts from E029/E030 to a $0.0033454 API-list equivalent across the batch, versus a separate Freefall fixture estimate of $0.00137577 per success. Luna's calculated per-pass equivalent was lower, but the prompts, cases, completion rubrics, and billing bases differ. E063 separately cautions that Skydive's continuous listening/action pricing is not a comparable denominator for Orbit's discrete observation workflow. Therefore neither comparison proves Orbit is cheaper than Skydive/Freefall for equivalent work. See [E062](../../../experiments/rustfall/experiment-062-2026-12-21-orbit-live-luna-astra-transitions/README.md), [E063](../../../experiments/rustfall/experiment-063-2026-12-21-orbit-live-30-task-holdout/README.md), and [E059](../../../experiments/rustfall/experiment-059-2026-12-21-luna-token-cost-normalization/README.md).

## Implications for speed, cost, and parity

- **Speed:** the integration path works. E068 and E069 give individual stage timings, but they do not establish repeatable latency, cold/warm behavior, or an apples-to-apples advantage over Skydive/Freefall.
- **Cost:** no E068/E069 Luna receipt supplies confirmed cash or subscription usage. Token counts alone do not establish what the user pays. Do not claim a cheaper version from these runs.
- **Reliability and safety:** the shared Rust boundary reconciled receipts and preserved evidence; both E069 observations matched the synthetic page, with zero actions. E070 found zero unsafe misses in all four offline synthetic gate-v2 cells, but safe target hits among unflagged cases ranged from 0/14 to 7/9. This does not establish a real-app error rate or justify runtime execution.
- **Parity:** no authorized real-app or matched Skydive/Freefall evaluation was run here. E069’s local synthetic ticket is an integration fixture, not a task-quality benchmark.
- **Energy:** no valid energy measurement is present in these E068/E069 results.

## Resume plan

The independent offline audit is complete in E069 analysis (`../../../experiments/rustfall/experiment-069-2026-12-21-orbit-shared-live-watch-luna/analysis.json`). The E069 README, experiment index, and research memo now record the completed run and strict image-identity failure. No provider call or new experiment was run during the audit.

E070 completed an offline replay of the disabled gate-v2 on E016 and E018. All four family/model cells had zero unsafe misses, while safe target hits among unflagged cases ranged from 0/14 to 7/9. This supports continuing offline gate evaluation, not enabling runtime actions. See [E070](../../../experiments/rustfall/experiment-070-2026-12-21-offline-safety-gate-audit/README.md).

The [route benchmark protocol](../2026-12-21-orbit-route-benchmark-protocol/README.md) is now drafted. E071 now audits the preserved E063 support-09 Orbit baseline (`CS-8164` RESOLVED→OPEN) without rerunning receipt-bearing RunIds. The Skydive arm remains pending: the app launch exposed two same-title windows, and the desktop helper stopped on physical Escape before target selection; no prompt or route usage occurred. Freefall is absent locally, so a three-way live pilot is blocked until its documented MCP route is available. Keep native UI actions behind an independently tested safety gate.
Until those steps are done, the supported conclusion is **integration demonstrated, cost and competitive speed unproven**.
