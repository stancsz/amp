# Experiment 012 · runtime model/context record smoke

> **Archive note.** The plan, desktop preview and machine-specific summary remain in the local run directory.

This synthetic-fixture Luna demo validates the new model-runtime fields in Rustfall's run record. The requested model was `qwen3.5:0.8b` with context 8,192. Ollama's generation response reported `qwen3.5:0.8b`, and the subsequent local `/api/ps` query reported runtime context 8,192; `runtime_context_matches_request` is true. The separate runtime check took 1 ms.

| Measure | Result |
|---|---:|
| Rustfall process wall | 5,772 ms |
| Model request | 5,237 ms |
| Ollama service time | 5,206.934 ms |
| Runtime context check | 1 ms |
| Preview annotation/write | 23 ms |
| Prompt / generated tokens | 453 / 210 |
| Actions proposed / executed | 1 / 0 |
| Direct local model API charge | $0 |
| Electricity | Unmeasured |

This was a cold-start one-case smoke, not a latency percentile or model comparison. It made no Astra call and no desktop action. Artifacts: plan (`plan.json`), preview (`preview.png`), summary (`summary.json`).
