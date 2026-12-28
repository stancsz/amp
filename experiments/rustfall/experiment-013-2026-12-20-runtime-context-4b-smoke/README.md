# Experiment 013 · 4B runtime-context smoke

> **Archive note.** The plan, desktop preview and machine-specific summary remain in the local run directory.

This synthetic fixture smoke checks the instrumented Qwen 3.5 4B route after a 0% GPU utilization check with only Qwen 0.8B resident. The generation response reported `qwen3.5:4b`; the post-response local `/api/ps` query reported context 8,192, equal to the request. The separate context check took 2 ms.

| Measure | Result |
|---|---:|
| Rustfall process wall | 5,437 ms |
| Model request | 5,380 ms |
| Ollama service time | 5,351.402 ms |
| Runtime context check | 2 ms |
| Preview annotation/write | 24 ms |
| Prompt / generated tokens | 453 / 160 |
| Actions proposed / executed | 0 / 0 |
| Cautions | 4 |
| Direct local model API charge | $0 |
| Electricity | Unmeasured |

This is a one-case cold-start runtime-verification smoke, not a percentile or a Freefall/Skydive speed comparison. It does not retroactively prove the runtime context of Experiment 009's earlier 4B batch. No Astra request or desktop action occurred. Artifacts: plan (`plan.json`), preview (`preview.png`), summary (`summary.json`).
