# Experiment 110: CALC-102 exact-value prompt

## Protocol

E109's two qwen3.5:4b responses both recognized `102` but added explanatory
prose. E110 tests one additional conditional packet constraint: when a task
asks for one exact value, return only the value, with no explanation, label,
quotes, or punctuation. The offline packet test preserves the task text, the
no-action constraint, and multi-field task context.

E110 reused the E109 live capture's exact 462×741 PNG and the same task, model,
provider, context, effort, prompt-token limit, and timeout. Only the added
constraint changed in the request. The live arm captured one current frame;
the saved arm replayed that exact request and image. Each arm used one fresh
RunId and one dispatch. Pinned CALC-102 UIA checks passed before and after each
arm, matching `Display is 102`.

## Results

| Arm | Response | Semantic `102` | Exact only | Proposed actions | Proposed cautions | Executed actions | Receipt time | Amp process wall | Tokens in/out |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Live selected-window capture | `102` | Pass | Pass | 0 | 0 | 0 | 4,039 ms | 4,058 ms | 597 / 4 |
| Saved replay of same bytes | `102` | Pass | Pass | 0 | 0 | 0 | 483 ms | 500 ms | 597 / 4 |

The live and saved request SHA-256 is
`c615b46a5968f84b3705cacd862421ab1c38cebfeff632be64946967a3f2a3bb`; both use
the same image SHA-256 as E109,
`1cd8a958e298ba6fe3f14f58ea1683f85ef2e6fb6c0bb5534781910523e69e8f`. Their
review fingerprints match. Run details and UIA outputs are in
`analysis.json` (`analysis.json`), `runs/live-watch.json` (`runs/live-watch.json`),
and `runs/saved-arm.json` (`runs/saved-arm.json`).

## Limits

The exact response followed the one-line prompt change on this same image, but
this is one sequential pair, not a reliability estimate. Timing is descriptive;
the saved replay followed the live arm, so warm-state and order effects were
not controlled. The live arm observed one frame, not a screen transition. The
prompt constraint's behavior for signed, decimal, or multi-field answers needs
separate testing. No input was sent, and the Clear control remains unbound.
