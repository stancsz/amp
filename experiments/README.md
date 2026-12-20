# Paired evaluation

## Freefall-inspired Rust prototype

The first [Rustfall experiment](rustfall/README.md) is a local screen-to-plan demo with a separate one-shot amp/Astra review arm. It captures only on explicit command, rejects cloud-tagged Ollama models, logs model latency/token counts, and does not inject desktop input. [Experiment 001](rustfall/FINDINGS.md) records the synthetic fixture result and open safety issue. Live Astra review and real-screen capture are not run in CI.

Experiments038–039 add an isolated Windows Graphics Capture HWND path and a matched saved-frame replay. WGC captured one synthetic Chrome window, and the integrated Rust release binary reproduced the app-surface hashes and passed the unchanged frame gate. Gated GPT-6.3 Astra used2 calls/0.6644 estimated Standard credits versus6 calls/1.9962 always, with no confirmed subscription USD. This is not Skydive/Freefall parity. See [E038](rustfall/experiment-038-2026-12-20-orbit-window-client-capture/README.md) and [E039](rustfall/experiment-039-2026-12-20-orbit-wgc-current-astra-replay/README.md).

Run `python experiments/compare.py` for a retrospective comparison on 40 archived tasks. A delayed hint wins case 2 over a matched second retry. A local syntax fix identified after inspection eliminates that advantage. Neither comparison estimates total spend.

For a new study, freeze task IDs, versions, prompts, profiles, attempt budget and objective checks before collecting outcomes. Use the same independent starting failure for each arm. Compare an unaided retry, local validation with a retry, and the same validation with one optional hint. Keep the scored set separate from development examples. Include failures and ties. Never count fake outputs as outcomes.

Record one line per matched case. These are illustrative fields, not observations.

```json
{"case":"example-1","retry":false,"local":true,"assisted":true,"calls":1,"hint_tokens":null}
```

Run `python experiments/compare.py matched.jsonl`. Each comparison reports IDs that only one arm solved, shared wins and shared failures. Unknown hint totals stay null. The scorer consumes already verified results. It cannot certify randomization, checker quality or held-out status.

## Current policy to test

- Verify completion, syntax and the negative control before a consultation. Never interrupt healthy progress.
- Keep the disputed option and compatibility constraint in product packets. Test compact-v1 only when the decisive evidence fits. Use full-evidence-v1 for long counterexamples.
- Keep the hint to one actionable correction. Compare a fresh unaided case after teaching and test a similar case where the method should be avoided.
- Do not promote routing based on self-reported confidence. Require a held-out gain over both controls and account for every arm's total usage before claiming savings.
