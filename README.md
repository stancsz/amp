# AMP · Scale Intelligence

**English** | [简体中文](README.zh-CN.md) · [Website](https://stancsz.github.io/amp/)

**Can $10 of inference do $1,000 worth of work?**

That's AMP's 100× cost target. Put a 4B model in charge of the everyday work. Spend frontier-model tokens only on the decisions that hold it up.

With tool plans from Astra, local Gemma 4 E4B went from **97 to 179 passes on 180 synthetic tasks**. Gemma wrote every final answer. On half the tasks, it never called Astra.

[Explore the experiment](docs/research/2026-12-21-4b-agent-v3/README.md) · [Install AMP](setup/README.md) · [Contributing](CONTRIBUTING.md)

## Collaborate

**What do you still pay Astra or Fable to do because a 4B model can't get it right?** That's the work I want to tackle next. My goal is to put frontier-level results within reach of more people, with a 4B model doing most of the work.

- [Show me where 4B falls short](https://github.com/stancsz/amp/issues/new?template=4b-gap.md). Share a small, sanitized example, the result you need, and what AMP with your 4B model got wrong. No paid comparison run required.
- [Help test a fix](https://github.com/stancsz/amp/issues/new?template=collaborate.md). Try a case on your setup and compare quality, retries, and cost per successful result.
- [Research with me](https://github.com/stancsz/amp/issues/new?template=experiment.md). Propose a way to get the same quality with fewer paid calls, or share an experiment that failed.

**My 3-day response SLA** starts when you submit a reproducible case. Within three calendar days, I'll post what I could reproduce and what I'll try next. I'll work on a fix and check it against your example. The deadline covers the first update. A fix may take longer.

## The math behind 100×

Suppose 1,000 tasks cost $1 each on your usual model. To finish the same work for $10, you could spend $5 running the small model on all 1,000 tasks and $5 on 100 short consultations at $0.05 each.

That's a hypothetical budget, not measured savings or provider pricing. The test is **cost per verified result**. Count retries, local compute, and any work you have to redo. The experiment below measured task success, not dollars.

## What helped the small model?

Giving Gemma another try added seven passes. The biggest gain came when Astra could tell it **which tools to use and in what order**. A local runner executed the plan. Gemma read the results and made the decision.

| Approach | Tasks passed |
| --- | ---: |
| Gemma alone | 97 / 180 (53.9%) |
| Gemma with retries | 104 / 180 (57.8%) |
| Gemma with tools and verbal hints from Astra | 135 / 180 (75.0%) |
| **Gemma with executable tool plans from Astra** | **179 / 180 (99.4%)** |
| Astra alone | 180 / 180 (100.0%) |

The study covered document synthesis, incident investigation, scheduling, unfamiliar APIs, new rules, and multi-step workflows. It used simulated tools and allowed up to three consultations per task. [See the one case Gemma missed and the study limits](docs/research/2026-12-21-4b-agent-v3/README.md).

## What you can install today

AMP is an agent skill and a Rust CLI. You supply the model and agent host. The installer doesn't bundle Gemma or reproduce the research workflow.

Your agent does the work, checks the result, and saves useful lessons locally. If one decision blocks progress, you can review the exact question and authorize **one request** to Astra. Your agent still has to verify the advice.

[Install AMP](setup/README.md), restart Codex, and try a task like this one.

> `$amp` Reconcile these two sales reports. Trace the difference to individual orders and check that the totals balance. If the refund policy is ambiguous, show me the question before asking Astra.

Routine work needs no extra API key. [Try the consultation flow offline](setup/README.md#try-it-offline) with a simulated response.

## Task telemetry

Run `amp learnings` to see what carries over to the next session in this project. Use `amp telemetry history` to inspect the evidence behind each lesson.

The CLI stores summaries locally in plain text and never uploads them. Keep sensitive details out of records. Set `AMP_TELEMETRY=off` to disable reads and writes. [Manage or remove records](setup/README.md#task-telemetry).

## Optional Astra advice

When a second opinion could change a decision, [review and authorize one question](skills/amp/SKILL.md#optional-astra-advice). Run `amp route` to check which provider AMP will use.

| `OPENAI_API_KEY` | Provider | Inputs |
| --- | --- | --- |
| Configured | OpenAI API | Text, PNG, JPEG |
| Absent | Codex subscription | Text, PNG, JPEG, WAV |

An invalid key or failed request ends the consultation. AMP never retries or switches providers after an error.

[Try it offline](setup/README.md#try-it-offline) · [Workflow comparison](docs/research/2027-01-01-single-agent.md) · [Changelog](CHANGELOG.md) · [License](LICENSE) · [Notices](NOTICE.md)
