# Amp Up

Amp Up is the Amp adapter for Orbit. Orbit owns the shared request validation, reviewed one-shot dispatch, and receipt-verification path used by both `amp-watch-window` and `amp-up-once`. The PowerShell wrapper delegates live and validate-only requests to that Rust core. It parses one JSON plan (including one outer Markdown fence) or a nonempty plain-text reply as an action-free summary; malformed JSON-shaped replies fail closed. It preserves `insufficient`/`abstained` receipts as no-action plans, bounds the proposal, and sends only the preview plan into Orbit's renderer. It does not capture a desktop or execute actions.

`amp-up.ps1` writes a fresh, non-overwriting run directory under `runs/<RunId>/`. Orbit preserves the request, input image, validation review, raw response as both `amp-response.stdout` and `amp-response.json`, receipt, exclusive `dispatch.once` marker, adapter result, and action-free preview. `-ValidateOnly` uses the same local validation path and does not dispatch. `-ReplayResponsePath` exercises parsing and preview from a saved response without inference and leaves Amp process wall time null. Never reuse a RunId after dispatch, including when a downstream wrapper step fails.

`amp-watch-replay.ps1` connects saved image sequences to the same wrapper. It uses Orbit's `frame-diff` for `gated` or `always` replay, then makes one Amp Up RunId per triggered frame. `-ValidateOnly` checks every selected request/attachment path without provider inference. `-AmpPath` and `-OrbitPath` select exact binaries for reproducible builds; the old `-RustfallPath` parameter remains an alias. Defaults use the project's debug binaries. This tool does not capture the desktop. Experiment034 records a three-frame Luna smoke and the limitations of its call-count comparison.

Before creating a RunId, Orbit checks that the selected provider is enabled in the selected binary. `-AmpPath` selects a specific build; by default it uses `target/debug/amp.exe`, which may not include the provider feature required for a live route. Use an already-installed build that advertises the chosen provider; generic packet validation alone does not establish provider availability.

Example local validation:

```powershell
.\experiments\rustfall\amp-up\amp-up.ps1 `
  -RequestPath experiments/rustfall/experiment-026-2026-12-20-luna-plan-adapter/runs/luna-smoke-001/request.json `
  -ImagePath experiments/rustfall/fixture.png -RunId qwen-validate-001 `
  -Provider ollama -Model qwen3.5:4b -Context 2048 -ValidateOnly
```

For the measured Qwen run and current limitations, see [Experiment027](../experiment-027-2026-12-20-amp-qwen-matched-smoke/README.md).

