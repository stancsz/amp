# Experiment081: task-specific exact format in Orbit descriptions

Status: one call completed; semantic fields were correct, but exact-format acceptance failed. E080 made two semantically correct WEB-017 observations but both added prose despite an exact-format task. E081 tested one narrow description-only system-prompt change: when the task specifies exact output, Orbit's `summary` should contain only that value. The JSON wrapper and no-action boundary remained unchanged.

## Frozen trial

- Input is E079's verified Edge WEB-017 capture: 1460 × 1029, SHA-256 `af5410bc9f44486b98601a0b1c1d368a41338f62ebb523fedd439617b12cb4e1`.
- Orbit is the rebuilt Windows MSVC debug binary, SHA-256 `f5d5043b5b8c7b8a32e98f99784555a44527aad23aadcf73ff4afdc7e90633b7`.
- Route is local `describe-preview`, model `qwen3.5:4b`, context 2048, maximum one call.
- Task is the same as E080 run 002: `Return exactly one line: WEB-017 / Pending. Do not include any other words or punctuation.`
- Expected `summary`: exactly `WEB-017 / Pending`.
- Score semantic correctness, exact-format correctness, proposed action count, caution count and executed action count separately. Exact-format failure is not an accepted exact-contract result, even if the fields are semantically correct.

## Result

Run `e081-description-exact-web017-001` completed one local call with the pinned input and rebuilt binary. The model identified WEB-017/Pending, but returned `A browser window displays a 'Support case' page for Case ID WEB-017 with status 'Pending'. A 'Resolve case' button is visible below.` Exact-format acceptance failed. Proposed actions, cautions, and executed actions were all zero. Requested and runtime context both matched 2048; the model was unloaded before and loaded after this one call. Orbit inference elapsed was 9,151 ms, Ollama total was 8,278 ms, and preview generation took 258 ms. See `runs/e081-description-exact-web017-001/assessment.json` and the preserved stdout/stderr and preview.

This single run does not show that the prompt clarification improves exact-format adherence. Preserve it as semantic-correct/format-fail evidence. The next implementation bet needs a route-level structured contract or a validator that reports format failure without rewriting model output into a pass.

## Limits

This is a single reused screenshot on one local model and does not establish general prompt compliance or reliability. It does not test live watcher prompting, real-app action, independent post-action verification, other apps, or comparator parity. E080's two failed-format records remain unchanged.
