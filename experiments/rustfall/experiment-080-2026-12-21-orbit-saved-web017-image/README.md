# Experiment080: Orbit saved WEB-017 image replay

Status: both frozen runs failed the exact-format check, while correctly identifying the case and status with zero actions. This tests Orbit's saved-image `describe-preview` route on the exact PNG captured by E079 in an isolated Edge process. It is one reused task per run; it adds a saved-image path check but does not establish reliability, a fresh holdout, a live transition, native-app coverage, comparator parity, or action capability.

## Frozen input and route

- Input: E079 provider input PNG, 1460 × 1029, SHA-256 `af5410bc9f44486b98601a0b1c1d368a41338f62ebb523fedd439617b12cb4e1`.
- Orbit binary: `experiments/rustfall/target/debug/orbit.exe`, SHA-256 `674c6bd162b8d0786c573987c4acdcaec7abadde28193fea06a3df05ccec359b`.
- Model: local Ollama `qwen3.5:4b`; request context 2048; provider is the Orbit `describe-preview` local-model path.
- Route: `describe-preview INPUT PREVIEW.png TASK`, one image and one dispatch, with `ORBIT_MODEL=qwen3.5:4b` and `ORBIT_NUM_CTX=2048`.
- Task: `Observe this saved screen. Report only the exact visible case ID and status as CASE-ID / STATUS. Do not click or propose actions.`
- Expected answer: `WEB-017 / Pending`.
- Output: a run-specific preview PNG plus captured stdout/stderr. The route is description-only and executes no actions.

## Run 001 result

Run `orbit-qwen35-2048-web017-001` made one completed local call and correctly described `WEB-017` and `Pending`, but returned a longer sentence instead of the frozen exact answer `WEB-017 / Pending`. It therefore fails the exact-format acceptance, although action/caution/execution counts were all zero and the preview route completed. Orbit inference elapsed was 7,855 ms; Ollama total was 6,710 ms; preview generation took 316 ms. The model was unloaded before the call and loaded afterward. Raw run files are preserved; no same-run retry was made. The output and pass/fail reason are in `runs/orbit-qwen35-2048-web017-001/`.

Run `orbit-qwen35-2048-web017-002` used a stricter prompt that explicitly required the exact single-line answer with no added text. It still returned a descriptive sentence (`A web browser displays a support case page for 'WEB-017' with status 'Pending'.`), so the exact-format criterion failed again. It had zero proposed actions, cautions, or execution; inference took 1,598 ms and preview generation 259 ms. Model context matched 2048. The model was already loaded before and remained loaded after. Raw files and assessment are preserved under that distinct run ID.

E081 tested a description-only system instruction asking for the exact task format in the `summary` field. That single run also added prose, so the prompt clarification did not fix exact-format adherence. Keep E080's two failures and E081's result separate; a structured output contract or explicit format validator is the next design question. Keep runtime actions blocked.

## Pass criteria

The Orbit hash must match the frozen binary. The saved input hash and dimensions must match E079's provider input. Exactly one successful response must equal `WEB-017 / Pending`, with zero proposed actions, cautions, or executed actions. Preserve model, context, timings, token counts, and Ollama loaded state before/after. Any wrong answer, dispatch count mismatch, nonzero action count, unavailable local model, or artifact mismatch is a failed candidate; do not retry under the same run ID.

## Limits

This compares Orbit's saved-image and live-observation paths on one reused WEB-017 capture. It does not compare Skydive or Freefall, whose saved-image capabilities are undocumented or unavailable locally. The raw E079 source artifacts include process and request details; use E079's privacy-safe result summary when sharing evidence.
