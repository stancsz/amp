# Experiment056: Orbit/Amp Astra telemetry replay

## Frozen protocol

See frozen-protocol.json (`frozen-protocol.json`). One fresh run of the Experiment046 generated invoice window will use the reviewed `codex` provider and `gpt-6.3-astra`. The task repeats E052's invoice observation to check the new telemetry path, so this is not an independent quality case. Before creating a run directory, the runner checks the selected Amp binary's local help for an enabled Codex provider. It removes `OPENAI_API_KEY` from the child environment, creates one isolated local Chrome app, and requires one gated frame and one provider dispatch. Rust validates the exact packet and attached frame immediately before the one-shot call. Desktop actions remain disabled.

## Acceptance

- The receipt confirms the selected `gpt-6.3-astra` profile and one dispatch.
- The event is schema v2; width and height equal the dimensions of that run's saved `input.png`.
- The summary is schema v2 and records one attempt, zero attempt errors, one dispatch and the correct receipt-latency sample count.
- The observation identifies invoice INV-731, `$8,240.00`, and Pending; no actions execute.
- The unique `e056` marker is preserved. Never retry this run after an uncertain dispatch.

## Result

The release binaries and Codex provider preflight passed. Run `astra-telemetry-001` produced one fresh marker and one completed `gpt-6.3-astra` dispatch. The saved receipt, Rust event, and summary agree on model, request ID, usage, and one provider dispatch. Rust's exact task result matched the rubric: invoice `INV-731`, `$8,240.00`, Pending; no action was proposed or executed.

| Measurement | E052 repeat | E056 | Boundary |
| --- | ---: | ---: | --- |
| First text | 3,265 ms | 2,182 ms | provider receipt |
| Receipt elapsed | 4,971 ms | 2,938 ms | provider receipt |
| Amp process wall | 4,990 ms | 2,964 ms | local Amp process |
| Watcher to summary | 6,231 ms | 3,405 ms | Rust watch route |
| Input / output tokens | 1,612 / 50 | 1,612 / 50 | provider receipt |

Both are single runs of the same synthetic task, provider, model, and image dimensions. The E056 latency values are lower, but two observations do not establish a speed distribution or a causal speedup. E056's all-attempt p50/p95 both equal3,066ms because there was only one attempt; they are plumbing checks, not meaningful tail estimates.

The saved PNG is1460×1029. Its Amp receipt reports a prepared image of1280×902. The receipt returned null confirmed USD and subscription units. At the published Standard rates, the observed Astra tokens estimate0.3724 ChatGPT credits; the separate API list-price equivalent is$0.014896. A Luna direct API estimate at the same token counts is$0.0001862, but this is counterfactual and Luna did not run. No whole-route energy was measured. See analysis.json (`runs/astra-telemetry-001/analysis.json`), cost-estimate.json (`cost-estimate.json`), and audit_run.py (`audit_run.py`).
