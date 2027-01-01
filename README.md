# AMP

AMP is a coding agent skill and a Rust CLI. One agent investigates the problem, makes the change, and runs the checks. It can carry verified lessons from one session to the next in the same project.

[Install or upgrade](setup/README.md) · [简体中文](README.zh-CN.md) · [Contributing](CONTRIBUTING.md)

## Try AMP in Codex

[Install AMP](setup/README.md), restart Codex, and give it a task in your project.

> Use `$amp` to find out why archived notes disappear from search. Reproduce it with a failing test, fix it, and check that deleted notes still stay hidden.

Look for the failing case, the change that fixed it, and the results of the checks the agent actually ran. If a check couldn't run, the agent should say what remains unverified.

For everyday tasks, invoke the skill in your prompt. You don't need to run the CLI yourself or configure an API key.

## Task telemetry

Before substantive work, the agent checks the project's saved lessons against the current code. Afterward, it can record the outcome, the evidence, and a lesson worth reusing. In the search example, a useful lesson might be “Test archived and deleted notes separately when changing the index.”

From the project directory, inspect the current lessons and the evidence behind a topic.

```sh
amp learnings
amp telemetry history search
```

The CLI stores summaries locally in plain text and never uploads them. Keep sensitive details out of records. Set `AMP_TELEMETRY=off` to disable reads and writes. [Manage or remove records](setup/README.md#task-telemetry).

## Optional Astra advice

When a second opinion could change a decision, [review and authorize one question](skills/amp/SKILL.md#optional-astra-advice). Run `amp route` to check which provider AMP will use.

| `OPENAI_API_KEY` | Provider | Inputs |
| --- | --- | --- |
| Configured | OpenAI API | Text, PNG, JPEG |
| Absent | Codex subscription | Text, PNG, JPEG, WAV |

An invalid key or failed request ends the consultation. AMP never retries or switches providers after an error.

[Try it offline](setup/README.md#try-it-offline) · [Workflow comparison](docs/research/2027-01-01-single-agent.md) · [Changelog](CHANGELOG.md) · [License](LICENSE) · [Notices](NOTICE.md)
