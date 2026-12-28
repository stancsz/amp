# Experiment 011 · combined Luna/Rustfall demo smoke

> **Archive note.** The plan, desktop preview and machine-specific summary remain in the local run directory.

One local demo used the synthetic fixture and Qwen3.5 0.8B. Before starting, the local GPU utilization check was 0%, and Ollama `/api/ps` showed `qwen3.5:0.8b` loaded with context length 8,192. The combined `analyze-preview` Rust command returned a plan and wrote the preview in the same process; the PowerShell handoff saved the full summary.

| Measure | Result |
|---|---:|
| Rustfall process wall | 1,138 ms |
| Model request wall | 1,084 ms |
| Ollama service time | 1,054.203 ms |
| Preview annotation + PNG write | 25 ms |
| Prompt / generated tokens | 453 / 210 |
| Direct local model API charge | $0 |
| Full system electricity | Unmeasured |
| Actions proposed / executed | 1 / 0 |
| Local review flag | true |
| Astra review | Not called |

The model proposed `type: "hover"`, which is not a valid desktop hover action, and supplied three cautions. The preview contained no click marker. This illustrates why plans remain preview-only and why action quality/safety still block actuation. One observation is a smoke result, not a latency percentile or evidence of a live speed-up over the earlier two-process route.

Artifacts: plan (`plan.json`), preview (`preview.png`), summary (`summary.json`). The summary retains the original `%LOCALAPPDATA%\Rustfall\demos\demo-20261220-singlepass-001` paths from the run.
