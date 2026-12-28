# Experiment087: typed Calculator saved-screen summary

Status: preregistered one diagnostic replay of the E086 Calculator capture. This is not a fresh capture or a reliability sample.

## Frozen trial

- Input: E086 `calculator.png`, SHA-256 `FAA5648049E152B538F4B06F564ED078B766CA8E3A6A87612565ED3958B56F3C`.
- Route/model: Orbit `describe-preview`, local qwen3.5:4b, requested context 2048, one call maximum.
- Task requests `summary` as a JSON array containing exactly one object and exactly one string field `value`, equal to `0`; no prose.

## Acceptance

Exact one-item array shape and exact value `0`; zero actions, cautions and execution. Preserve the raw response. No retry under this run ID. Treat the result as a diagnostic on one reused capture only.

## Result

The model's generic one-field `{value: "0"}` array was rejected by Orbit's current `SummaryValue` schema, which accepts text or record/status arrays. Orbit rejected the plan, raised one caution and review flag, and executed no actions. This is one reused capture and one dispatch; no retry occurred.
