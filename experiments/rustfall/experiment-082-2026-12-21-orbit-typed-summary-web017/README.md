# Experiment082: typed saved-screen summary for WEB-017

Status: one typed-summary call passed its frozen acceptance. E080's exact slash-string task and E081's prompt clarification both produced semantically correct prose but missed exact string equality. E076 previously showed that Orbit's parser accepts a one-item `{record_id,status}` summary array. E082 tested that typed summary contract on the same saved WEB-017 capture.

## Frozen trial

- Input: E079's verified capture PNG, 1460 × 1029, SHA-256 `af5410bc9f44486b98601a0b1c1d368a41338f62ebb523fedd439617b12cb4e1`.
- Binary: rebuilt Windows MSVC Orbit debug binary, SHA-256 `f5d5043b5b8c7b8a32e98f99784555a44527aad23aadcf73ff4afdc7e90633b7`.
- Model and route: local Ollama `qwen3.5:4b`, `describe-preview`, requested context 2048, one call maximum.
- Task requests one summary array item with exactly the `record_id` and `status` fields; expected values are `WEB-017` and `Pending`.
- Score semantic correctness, typed shape/field equality, actions, cautions, and executed actions separately. A prose summary is not a typed-contract pass even if the values appear in the prose.

## Result

Run `e082-typed-summary-web017-001` completed one local call and returned exactly `[ { record_id: "WEB-017", status: "Pending" } ]` as the summary value. The typed shape and both field values matched. Proposed actions, cautions, and executed actions were all zero. Model and requested/runtime context matched `qwen3.5:4b` / 2048. The model was unloaded before and loaded after; Orbit inference took 4,835 ms, Ollama total was 4,000 ms, and preview generation took 252 ms. The exact checked output and run metrics are in `runs/e082-typed-summary-web017-001/assessment.json`.

This is one reused screenshot. The typed contract succeeded for this call, but broader adherence and reliability remain unmeasured. The exact slash-string contract failed in both E080 calls and after the E081 prompt change.

## Limits

One reused screenshot and one local model call do not establish broad schema adherence, reliability, a fresh holdout, live prompt compliance, comparator parity, or action capability. Actions remain blocked.
