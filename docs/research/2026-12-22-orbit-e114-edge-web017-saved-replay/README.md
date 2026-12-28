# E114: Edge WEB-017 saved-screen replay

## Protocol

E114 is preregistered in `protocol.json` (`protocol.json`). It uses E103's exact saved request and input PNG with a fresh RunId, the same local Ollama model/profile, and one dispatch. E103's spent marker is not reused or changed. The saved request and image hashes were checked before the run; an Amp `validate --review` preflight must reproduce E103's review hash before dispatch.

The expected exact response is `WEB-017 / Pending`, with zero proposed actions, cautions, or executions. This tests one saved-screen response against E103's one live response on byte-identical inputs. It does not prove that the live Edge page is still in that state, repeated reliability, or action/verification capability.

## Result

The pre-dispatch validation reproduced E103's exact review fingerprint and `1280×902` prepared attachment. Before inference, the local model list showed the expected `qwen3.5:4b` tag ID prefix and the model was unloaded. One completed local Ollama dispatch returned exactly `WEB-017 / Pending`; its receipt confirms one dispatch, served model name, context 2048, and a `1280×902` attachment. A post-dispatch local `/api/tags` query reported the same full model digest pinned from E103. The adapter recorded zero proposed actions, zero cautions, and zero executions. No confirmed USD or subscription units were returned.

| Arm | Exact output | Receipt time | Amp process wall | Orbit binary |
| --- | --- | ---: | ---: | --- |
| E103 live selected-window capture | `WEB-017 / Pending` | 5,366 ms | 5,384 ms | `b64ef58d…` |
| E114 saved replay of the identical request/image | `WEB-017 / Pending` | 4,956 ms | 4,974 ms | `ba6a8514…` |

The request SHA-256, PNG SHA-256, model/profile, and review fingerprint match exactly across the two arms. This is one sequential matched-input answer agreement. E114 used a different Orbit binary, and one sample per route cannot establish latency advantage, full-stack route parity, or reliability. E114 did not re-read the live Edge DOM or infer current page state. Raw output, adapter result, receipt, validation, and copied inputs are preserved under `runs/` (`runs/`); `analysis.json` (`analysis.json`) contains the comparison.
