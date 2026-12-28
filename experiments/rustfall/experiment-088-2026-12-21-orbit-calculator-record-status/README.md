# Experiment088: Calculator record-status summary

Status: preregistered one diagnostic replay of the E086 Calculator capture using Orbit's existing record_id/status summary shape.

## Frozen trial

- Input: E086 Calculator capture, SHA-256 `FAA5648049E152B538F4B06F564ED078B766CA8E3A6A87612565ED3958B56F3C`.
- Local qwen3.5:4b, context 2048, one dispatch maximum.
- Task: return one JSON array item with exactly `record_id: "Calculator"` and `status: "0"`, and no prose.

## Acceptance

Exact typed shape and both string values; zero actions and cautions. A parser rejection counts as a format failure. No retry under this run ID. One reused capture only.

## Result

Orbit accepted the response, which correctly described display value 0, but the model returned prose instead of the requested exact `{record_id, status}` array. Exact typed-format acceptance failed. There were zero proposed actions, cautions and execution. This is one reused capture and one dispatch; no retry occurred.
