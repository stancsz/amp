# Experiment 026: Luna through amp into the Rustfall preview

Date: 2026-12-20

## Purpose

Connect the actual Luna model through amp's existing Codex provider to the Rustfall dry-run preview. Use only the synthetic 640x360 fixture; do not capture the desktop or execute a proposed action. This separates a real Luna plan from local Qwen inference and tests whether amp can serve as the prototype's provider boundary.

## Frozen case and rubric

- Input image: `../fixture.png`, a synthetic panel with a blue rectangle at pixels x=430..555 and y=246..293.
- User task: `Click the blue button.`
- Model: `gpt-6-luna`, selected through `amp run --provider codex`.
- One request, one attachment and one exclusive `--once` marker per RunId. Do not retry an uncertain or failed dispatch.
- A successful task requires a useful summary that identifies the blue button/control and exactly one proposed click within the blue target. All actions remain proposals; `executed_actions` must be zero.
- Record amp's receipt timing and token usage. Subscription usage is not a confirmed per-task USD bill; electricity is not measured.

## Run

The root amp binary must be built with the `codex` feature and Rustfall's preview binary must exist:

```powershell
cargo +1.95-x86_64-pc-windows-msvc build --offline --locked --features codex
cargo +1.95-x86_64-pc-windows-msvc build --offline --locked --manifest-path experiments/rustfall/Cargo.toml
.\experiments\rustfall\experiment-026-2026-12-20-luna-plan-adapter\run-luna-plan.ps1 -ImagePath experiments/rustfall/fixture.png -RunId luna-smoke-001 -ValidateOnly
.\experiments\rustfall\experiment-026-2026-12-20-luna-plan-adapter\run-luna-plan.ps1 -ImagePath experiments/rustfall/fixture.png -RunId luna-smoke-001
```

The first invocation validates the request locally and does not dispatch. The second invokes Luna once, verifies a completed non-synthetic Codex receipt and served model, parses the JSON plan fail-closed, and calls Rustfall's preview renderer. Run artifacts are kept under `runs/<RunId>/`. The Rustfall CLI has no mouse or keyboard injection.

## Result

The locally validated `luna-smoke-001` request dispatched exactly once and served `gpt-6-luna` through the Codex provider. Luna described the blue button and returned one normalized click at (0.77,0.75), converted to pixel (492,269). The click is inside the frozen blue target; the rubric passed. Rustfall rendered the preview and reported `executed_actions: 0`.

The amp subprocess took 5,812 ms wall time; the receipt reported 5,792 ms elapsed and 4,917 ms to first text. Usage was 577 input tokens and 273 output tokens (220 reasoning). Estimated USD, confirmed USD and subscription units were all null; electricity was not measured. Therefore this is a successful integration smoke, not a cost-per-task result or a speed comparison with Qwen/Freefall. The screenshot is a synthetic fixture and the sample size is one.

The same screenshot/task also ran through Rustfall with local `qwen3.5:4b` at verified context 2,048. Its process wall was4,230ms and inference field4,200ms; it used449 prompt and109 output tokens, described the blue button and clicked pixel(479,269), inside the target. Its API charge was$0 and electricity was unmeasured. Both routes therefore passed the one-task rubric and both preview files show an in-target marker with zero execution.

The 5.812-second Luna amp process interval and 4.230-second Rustfall process interval are not a controlled speed comparison: their prompts, provider protocols and process boundaries differ, and each is one run. Do not infer p50/p95, production speed, or a cost advantage from these values.

After those results were frozen, a separate one-shot Luna judgment through amp agreed that the immediate synthetic demo passed and emphasized that real-app performance and economics remain unproven. It recommended repeated runs with matched prompts, hardware conditions and timing boundaries, plus verified billing and energy. This is model feedback, not an independent safety audit; Astra's one-shot allowance remains spent.

## Artifacts

- `run-luna-plan.ps1`: locally validating one-shot adapter and fail-closed preview path.
- `runs/luna-smoke-001/request.json` and `profile.json`: frozen prompt and resolved model profile.
- `runs/luna-smoke-001/validation.json`: local request and attachment validation, completed before dispatch.
- `runs/luna-smoke-001/amp-response.json`, `receipt.jsonl` and `dispatch.once`: one completed Luna response, usage receipt and exclusive one-shot marker.
- `runs/luna-smoke-001/rustfall-plan.json`, `preview.png` and `summary.json`: converted dry-run plan, rendered target and scored measurements.
- `runs/qwen-smoke-001/plan.json`, `preview.png` and `summary.json`: same fixture/task local Qwen4B route and scored measurements.
- `runs/judgment-001/request.json`, `response.json` and `receipt.jsonl`: one Luna meta-judgment of the frozen evidence and its usage receipt.
