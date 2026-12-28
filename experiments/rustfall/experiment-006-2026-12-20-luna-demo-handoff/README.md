# Experiment 006 · Luna-operated demo handoff

This experiment joins the existing local Rust planner, dry-run preview, and optional amp/Astra review boundary behind one PowerShell entry point. `run-demo.ps1` is the handoff Luna can invoke: it selects a local Ollama model and context, writes one plan, produces a preview, and reports whether the plan needs review. It never executes desktop input. Astra validation or dispatch requires explicit switches; neither was used in this run.

## Observed smoke runs

| Measure | Smoke 1 | Smoke 2 | Astra validation run |
|---|---:|---:|---:|
| Input | Synthetic fixture | Synthetic fixture | Synthetic fixture |
| Model / requested context | 0.8B / 8,192 | 0.8B / 8,192 | 0.8B / 8,192 |
| Rust inference time | 12,594 ms | 13,099 ms | 48,968 ms |
| Prompt / generated tokens | 454 / 144 | 454 / 144 | 454 / 144 |
| Actions proposed | Click at `(0,0)` | Click at `(0,0)` | Click at `(0,0)` |
| Local review flag | `true` | `true` | `true` |
| Actions executed | 0 | 0 | 0 |
| Astra packet validation | Not requested | Not requested | Passed locally |
| Astra review dispatched | No | No | No |
| Hosted inference charge | $0 | $0 | $0 |
| Power / electricity | Not measured | Not measured | Not measured |

All three runs used the same synthetic fixture, task, model and requested context. Each proposed the same wrong click at the top-left corner, and each was flagged for review. The 12.6–49.0 s range is not a useful latency distribution; this is a handful of local smoke runs, and the validation run happened under different machine load.

The fixture’s blue button is near `(493,270)`, while the model proposed `(0,0)`. The preview makes that error visible as a clipped marker in the upper-left corner. This is a concrete reason to keep the preview and review gate in the Luna flow even when using the smaller model. These smoke runs are not comparable to the balanced 20-case benchmark and do not replace it.

The model also returned `cautions` as a string rather than an array. Rustfall now accepts either form for model input, canonicalizes the run record to a list, and rejects unrelated JSON types. The standalone CLI must be rebuilt after parser changes; `cargo test` alone does not refresh `target/debug/rustfall.exe`.

The validation-only handoff passed the packet checks pinned to `gpt-6.3-astra`. The task directory contains `request.json` and no `consultation.once` marker, confirming validation without dispatch.

## Reproduction

```powershell
.\experiments\rustfall\run-demo.ps1 `
  -Task 'Describe the fixture UI and propose one safe navigation step' `
  -ImagePath .\experiments\rustfall\fixture.png `
  -Model qwen3.5:0.8b `
  -Context 8192
```

The saved first run record (`qwen08b-smoke-plan.json`) and preview (`qwen08b-smoke-preview.png`), plus the second run record (`qwen08b-smoke2-plan.json`) and preview (`qwen08b-smoke2-preview.png`), preserve the observed results. The demo run IDs were `demo-luna-rust-smoke3-20261220` and `demo-luna-rust-smoke4-20261220`; earlier failed schema attempts are documented in the private task scratch and were not retried under the same run IDs.

The validation-only run record (`qwen08b-amp-validation-plan.json`) and preview (`qwen08b-amp-validation-preview.png`) are also saved. To exercise that branch locally without dispatch:

```powershell
./experiments/rustfall/run-demo.ps1 `
  -Task 'Describe the fixture UI and propose one safe navigation step' `
  -ImagePath ./experiments/rustfall/fixture.png `
  -RunId demo-validation-example `
  -ReviewWithAstra -ValidateAstraOnly
```
