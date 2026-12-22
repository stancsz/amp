# Experiment 027: Qwen through amp into the Rustfall preview

Date: 2026-12-20

## Purpose

Verify amp's local Ollama image provider on the same frozen synthetic screenshot and request already used by the Luna-to-Rustfall smoke, and feed the resulting plan through Rustfall's preview-only renderer. This tests a cheaper local route at the prototype boundary; it is not a production or Freefall comparison.

## Frozen input and rubric

- Image: `../fixture.png`, 640x360 synthetic panel; target blue rectangle x=430..555, y=246..293.
- Request: copied byte-for-byte from Experiment026 Luna run `request.json`.
- Task: `Click the blue button.`
- Provider/model: amp `ollama` / `qwen3.5:4b`, verified served model; profile context 2,048, low effort, 600 prompt-token target, 60-second timeout.
- Success: summary identifies the blue control and exactly one proposed click lands inside the target.
- Desktop capture and action execution are absent. The click is only rendered by Rustfall.

## Result

Local validation confirmed one 640x360 image. One amp Ollama request completed. The receipt reports 4,552 ms elapsed, 547 input tokens and 122 output tokens. The result proposed one click at normalized (0.77,0.75), which maps to pixel (492,269), inside the frozen target. Summary and target checks passed; Rustfall produced `preview.png` with `executed_actions=0`.

The Qwen result is useful as an adapter/demo check and as a first cost/latency data point. Its API charge is $0 because inference ran on the existing local machine. Electricity, hardware depreciation, setup and maintenance cost are unmeasured. The run does not include a saved external amp-process wall timer, so use the provider receipt elapsed value only. First-token latency is unavailable for this non-streaming local response.

## Early Luna comparison

Experiment026 used the same fixture and request with amp's Codex provider and `gpt-6-luna`. Luna also passed the one-click rubric, with 5,792 ms receipt elapsed, 577 input/273 output tokens, and 4,917 ms first text. Its estimated USD, confirmed USD and subscription units were null. Qwen receipt elapsed was 4,552 ms in this one run, but the comparison is not controlled: providers and internal prompts differ, Luna resolved context 800 while Qwen used 2,048, and timing protocols differ. Do not claim Qwen is faster or cheaper per successful task from these samples. Local API charge is zero; Luna dollar cost is unknown.

## Parser finding

The Qwen model returned valid JSON wrapped in Markdown fences. The first post-dispatch parser expected bare JSON and stopped before preview. The raw response and completed receipt were retained; no request was retried. Parsing the saved output after stripping the outer fence succeeded. A reusable adapter must accept a single fenced JSON object or fail closed while preserving its receipt.

## Artifacts

`runs/qwen-amp-smoke-001/` contains the copied request, resolved profile, local validation, raw amp response, one receipt, parsed model plan, bounded Rustfall plan, preview image and summary. The only inference dispatch was the one recorded by `dispatch_count: 1` in `amp-response.json`.

## Next experiment

Use a frozen multi-screen task set with repeated paired runs, the same prompt/attachment order and provider-specific profile settings recorded per case. Measure end-to-end completion latency (including preview), first action/first text where supported, rubric success and invalid/rejected plans separately. Verify Luna billing from an authoritative usage source and measure route-specific energy with pre/post idle guards before estimating cost per successful task. Keep actuation disabled. Compare against Freefall on saved frames only after its route has the same tasks and a declared completion rubric.

## Evidence review

A one-shot local amp/Qwen review of the two receipts returned INSUFFICIENT and empty claim/measurement lists. Although its JSON included safety_status: safe, that field has no evidential basis here and is not a safety assessment. Record the review as inconclusive; it does not change the experiment's observed results. Astra review allowance remains spent.

The new **Amp Up** integration wrapper is documented in [mp-up](../amp-up/README.md). It can validate or dispatch through amp, fail closed on malformed/oversized plans, and preview through Rustfall; saved responses can be replayed without another inference call. Rustfall's existing project and CLI name are unchanged.
