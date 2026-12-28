# Experiment 109: CALC-102 live and saved description observation

## Protocol

The existing visible Calculator window was in Standard mode with the completed
expression `17 × 6 =` and display `102`. The initial preflight and live arm
were bracketed by Orbit's pinned `task-verify`; both reads matched the unique
`CalculatorResults` Name exactly as `Display is 102`. The saved replay was
followed by another exact UIA read. A pre-saved-arm UIA read was run, but its
raw output was not saved; the live postcheck is the preserved verification
nearest in time before that replay. The saved-arm precheck's output and time
were not retained. No input was sent.

The live arm captured one frame from the selected Calculator HWND and dispatched
one local Ollama request. The saved arm reused the live arm's exact
`request.json` and `input.png` bytes with the same model and profile. Both
validation review fingerprints match. Each arm used one fresh RunId and had no
retry. The preflight and exact commands are recorded under `runs/`.

## Results

| Arm | Model result | Semantic `102` | Exact answer only | Proposed actions | Proposed cautions | Executed actions | Receipt time | Amp process wall | Tokens in/out |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Live selected-window capture | A paragraph reports `102` and describes the screen | Pass | Fail | 0 | 0 | 0 | 4,462 ms | 4,479 ms | 572 / 87 |
| Saved replay of the same bytes | A paragraph reports `102` and describes the screen | Pass | Fail | 0 | 0 | 0 | 653 ms | 672 ms | 572 / 58 |

Both arms used `qwen3.5:4b` through local Ollama. The 462×741 input image SHA-256
is `1cd8a958e298ba6fe3f14f58ea1683f85ef2e6fb6c0bb5534781910523e69e8f`; the
request SHA-256 is
`1a7633f84aca42cdcab3c7e34d9260c2a5f57e360eb4a9ec03eb7fd1141a181d`. The review
fingerprint is identical across both arms. Details and verification outputs are
in `analysis.json` (`analysis.json`), `runs/live-watch-run.json` (`runs/live-watch-run.json`), and
`runs/saved-arm-run.json` (`runs/saved-arm-run.json`).

## Limits

This is one paired observation of one image, not a speed or cost winner. Both
routes recognized `102` but failed the exact-only format request. The watcher
captured one current frame; it did not observe a screen transition. No cash or
subscription usage was returned. The action control remains unbound and the
action route remains disabled. This does not benchmark Skydive or Freefall, or
complete the Notepad, Edge, or VS Code tasks.
