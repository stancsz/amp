# Experiment 068 — Orbit shared Amp Up boundary

## Question

Can Orbit own Amp validation, one-shot dispatch, receipt verification, and evidence writes so `amp-up.ps1` and the live Rust watcher share the same implementation?

## Frozen smoke protocol

Use a generated Orbit fixture and a minimal read-only observation request. First run `amp-up.ps1 -ValidateOnly` with the fake provider, which must not dispatch. Then run the same request once through the PowerShell wrapper with `Provider fake`. Verify a single synthetic receipt, one dispatch, preserved request/image/validation/raw-response/receipt/marker artifacts, and an action-free Orbit preview. No model inference is used in the fake-provider smoke.

## Shared boundary and verification

`amp-watch-window` and `orbit amp-up-once` now call the same Rust validation and reviewed one-shot/receipt path. `amp-up.ps1` delegates live and validate-only runs to `orbit amp-up-once`; saved-response replay remains offline. Orbit records the request, image, validation output, response stdout and JSON, receipt, exclusive `dispatch.once`, adapter result, and preview. The wrapper fails closed when its adapter result does not reconcile with the response.

The first fake wrapper dispatch (`e068-fake-01`) completed once in the fake provider, but the PowerShell step then failed because Rust had preserved the response as `amp-response.stdout` while the wrapper expected `amp-response.json`. Its one synthetic receipt and marker are preserved under `../amp-up/runs/e068-fake-01`; that RunId was not reused. The shared core was fixed to preserve both names. A fresh fake run passed the independent audit: validate-only created no marker or receipt; `e068-fake-03` reconciled one synthetic receipt, matching response ID, byte-identical request/image copies, an action-free preview, and zero executed actions. Fake process/receipt times were 51/36 ms and are only local harness overhead. Fake boundary audit (`analysis.json`)

## Single Luna wrapper smoke

The default `target/debug/amp.exe` did not advertise Codex as enabled. Its validate-only preflight stopped before creating a run directory, with no dispatch. The already-installed `target/amp-4b-agent-v3/debug/amp.exe` did advertise Codex; a separate validate-only run passed before the live smoke. The selected Amp binary and hashes are recorded in luna-preflight-attempt.json (`luna-preflight-attempt.json`).

One fresh request on the generated 640×360 Orbit fixture completed through `amp-up.ps1`, Orbit, and Amp's Codex route as RunId `e068-luna-01`. The receipt served `gpt-6.3-astra`, recorded one non-synthetic completed dispatch, 424 input and 54 output tokens, and 4.176 s receipt time. First text arrived at 3.595 s; Orbit's Amp process wall was 4.195 s. The observation matched the visible fixture: a dark header, white panel, pale gray bar, divider, and blue button at the lower right. The plan and preview had zero actions; zero actions executed. Confirmed USD, estimated USD, and subscription units are null, so this run has no cash-cost result. Luna audit (`luna-analysis.json`)

This is one synthetic image request, not a repeated speed measurement, real-app result, whole-route energy measure, or Skydive/Freefall parity evidence. The live route needs an Amp binary built with the Codex feature; the default debug binary in this workspace does not include it.

Offline evidence:

```powershell
cargo +1.95-x86_64-pc-windows-msvc test --manifest-path experiments/rustfall/Cargo.toml --locked --offline
cargo +1.95-x86_64-pc-windows-msvc clippy --manifest-path experiments/rustfall/Cargo.toml --locked --offline --all-targets -- -D warnings
python -B experiments/rustfall/experiment-068-2026-12-21-orbit-shared-amp-up-boundary/audit_live.py
python -B experiments/rustfall/experiment-068-2026-12-21-orbit-shared-amp-up-boundary/audit_luna.py
```
