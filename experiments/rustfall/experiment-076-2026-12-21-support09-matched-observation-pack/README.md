# Experiment 076: support-09 matched-observation input pack

## Purpose and status

This folder contains an offline input pack for a one-case matched-observation compatibility smoke. It uses the frozen E063 `support-09` synthetic Support Desk case (`CS-8164`) and its initial and changed screen captures. The evaluator-only expected visible states are `RESOLVED` then `OPEN`.

This is historical compatibility material, not a fresh holdout or an independent Orbit score. The E063 Orbit run already observed both states with zero actions. Reusing its images can check whether an image-input route accepts the same evidence; it cannot reproduce a live transition, reset behavior, or independent real-app readback. The pack contains two canonical PNGs, a route-facing `active-task.json` (`active-task.json`), `manifest.json` (`manifest.json`), and evaluator-only `scoring.json` (`scoring.json`). Orbit's local saved-image route was run on both frames; Skydive and Freefall were not run on saved images.

## Provenance

Source case data and protocol are:

- E063 frozen cases (`../experiment-063-2026-12-21-orbit-live-30-task-holdout/frozen-cases.json`), SHA-256 `6942FF8F88C5D883B080991E3A1DBE8C72D0796611EE1CC2EE3C6EACCD480505`.
- E063 frozen protocol (`../experiment-063-2026-12-21-orbit-live-30-task-holdout/frozen-protocol.json`), SHA-256 `6DB19C314A50663C6B5AA110BB6DA4A5EBB97C913F1CFC70F22040E6484F10AA`.
- E063 support-09 harness manifest (`../experiment-063-2026-12-21-orbit-live-30-task-holdout/runs/dispatch/support-09/harness-manifest.json`), SHA-256 `1B5A99120FC08990C48F5F7DB334154BD2A2D1BF3B1B9D0E488C78CB8AE17359`.

The original E063 frame pairs match byte-for-byte across Luna and Astra runs. Each initial PNG is 1460 × 1029 pixels, 112,710 bytes, SHA-256 `0AF1E7A006E8C86A1D958B76889C3C5FD4F02FCF733BFD225F13420CA1260986`. Each changed PNG is 1460 × 1029 pixels, 111,833 bytes, SHA-256 `5B7EDC1CEB0B70468596F3A39631A4725BD1A297574DAB210A7CB92B8B25B7AB`.

The corresponding source files are:

- Initial, Luna: `../experiment-063-2026-12-21-orbit-live-30-task-holdout/runs/dispatch/support-09/gpt-6-luna/driver-output/amp-runs/e063-support-09-luna-1797825757052-f0001/input.png`.
- Initial, Astra: `../experiment-063-2026-12-21-orbit-live-30-task-holdout/runs/dispatch/support-09/gpt-6.3-astra/driver-output/amp-runs/e063-support-09-astra-1797825751011-f0001/input.png`.
- Changed, Luna: `../experiment-063-2026-12-21-orbit-live-30-task-holdout/runs/dispatch/support-09/gpt-6-luna/driver-output/amp-runs/e063-support-09-luna-1797825757052-f0003/input.png`.
- Changed, Astra: `../experiment-063-2026-12-21-orbit-live-30-task-holdout/runs/dispatch/support-09/gpt-6.3-astra/driver-output/amp-runs/e063-support-09-astra-1797825751011-f0003/input.png`.

The pack copies one canonical initial and one canonical changed PNG from E063 to `inputs/initial.png` and `inputs/changed.png`, while retaining both original source paths and hashes in its manifest. The pack-local copies are byte-identical to the Luna/Astra matched pairs. Do not reuse E063 request payloads as active task input: they contain a historical HWND and frame index. Do not copy model answers or receipts into route-facing inputs. Keep the exact task prompt separate from evaluator-only expected values.

## Reuse boundaries

The task is read-only and uses generated synthetic UI evidence. A compatibility smoke sends one independent request per input ID, reusing the same task text and attaching only that selected frame. It requires the exact top-level `summary` key and one compact JSON summary object with exactly `record_id` and `status`, then scores each frame against its expected value. Send the route only `active-task.json` and one selected PNG; keep `manifest.json` provenance and evaluator-only expected values out of route input. The historical screenshots do not establish a current target binding or a live app reset.

E063 is the source of the Orbit-side observation baseline: its live watcher captured a synthetic HWND and dispatched two read-only observations per model, with desktop actions disabled. E076 does not reuse or extend those scores. It does not measure live screen changes, task completion, action execution, safety, real applications, route parity, speed, or cost. Any future route-specific outputs must be reported separately from the E063 baseline, and unsupported or unavailable arms must be marked N/A with the evidence-based reason.

The [route benchmark protocol](../../../docs/research/2026-12-21-orbit-route-benchmark-protocol/README.md) defines the broader live and saved-screen scope. The current action boundary remains as described in [E073](../experiment-073-2026-12-21-one-click-boundary-audit/README.md): mock-only review, with no concrete native input backend or independent application-state verifier.

## Route capability and host status

| Route | Documented capability | Saved-image status | Host status and E076 interpretation |
| --- | --- | --- | --- |
| Orbit | E063 demonstrates live synthetic screen observation with actions disabled. Orbit's image-input commands accept a saved image path (CLI source (`../src/main.rs`)). | E076 ran both saved-image inputs and exactly matched the reused E063 labels. | Orbit's local saved-image route ran successfully on this host. This is a new saved-image compatibility result on historical inputs, not a new live-observation result. Native action and independent application readback remain blocked. |
| Skydive | OpenAI documents live screen observation and desktop actions in the ChatGPT desktop app for Windows and Mac. | Frozen-image replay is not documented in the [official announcement](https://openai.com/index/meet-skydive/) or [Help Center](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows). | A 2026-12-21 read-only reinspection found two same-title windows, one visible with a black surface and one minimized; the lower-integrity helper could not inspect or activate the minimized window owned by a higher-integrity process. After the duplicate was closed, one window remained but was minimized, so no ready surface could be verified and no prompt was submitted. Account eligibility remains unverified. No E076 route run. See the [route benchmark preflight](../../../docs/research/2026-12-21-orbit-route-benchmark-protocol/README.md#route-support-known-so-far). |
| Freefall | The [current README](https://github.com/walidboulanouar/freefall/blob/main/README.md#use-it-from-other-agents-mcp) documents live MCP observation, task, decision, and gated action tools. | Current MCP docs describe the latest screen frame; arbitrary saved-image ingestion is unverified. README `replay` reports timing logs, not screenshot replay. Historical E022/E023 adapters are separate routes. | `freefall` is not installed or on PATH according to the route protocol. No local service preflight or E076 route run. Windows/Linux are described upstream as preview. |

Documented route capability does not prove that a route is usable on this host. Availability and account access are separate from the saved-image input contract.

The pack `manifest.json` (`manifest.json`) records artifact provenance and states that host availability was not assessed before route execution; the route outcomes in this README are the later E076 results.

## E076 Orbit result

The local Orbit arm used `qwen3.5:4b` at 8,192 requested and reported runtime context tokens. Each frame was sent in a separate `describe-preview` request with the same task text. Both normalized summaries matched the evaluator labels exactly; both had zero action proposals, zero executed actions, no plan rejection, and no review flag. Raw run records and the computed result summary are in `runs/orbit-qwen3.5-4b-parser-v1` (`runs/orbit-qwen3.5-4b-parser-v1/`).

| Input | Observed summary | Result | Orbit client inference elapsed | Ollama server total | Preview elapsed |
| --- | --- | --- | ---: | ---: | ---: |
| `initial` | CS-8164 / RESOLVED | Exact match | 6,792 ms | 5,727 ms | 332 ms |
| `changed` | CS-8164 / OPEN | Exact match | 1,680 ms | 676 ms | 320 ms |

These two historical frames are a compatibility smoke only. `Orbit client inference elapsed` is the client-side `inference_ms` field, not end-to-end task latency or pure model-token time. In this sequential pair, the first request was slower than the second; two calls do not support a stable speed estimate, and startup state is not separately recorded. Before the parser update, the same two calls were rejected because the Rust model-plan parser required a string summary; those original failed records remain under `runs/orbit-qwen3.5-4b` (`runs/orbit-qwen3.5-4b/`) as pre-fix evidence. The updated parser accepts either the prior string summary or a single exact `{record_id,status}` object in an array and preserves the array in the run record. No action execution path changed.

## Limits

This pack makes no route-parity, action-safety, live-change, real-app, stable-performance, reliability, or cost claim. Skydive saved-image replay is undocumented; Freefall's current MCP saved-image support is unverified and its local route is unavailable. Orbit completed both saved-image calls with exact status matches on this reused case. Keep unsupported routes N/A and distinct from failures.
