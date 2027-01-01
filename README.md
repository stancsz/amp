# AMP

[Install or upgrade](setup/README.md) · [简体中文](README.zh-CN.md) · [Contributing](CONTRIBUTING.md)

AMP gives one agent responsibility for investigating a task, making the change and verifying the result. Routine work needs no AMP commands, account or journal.

> Use $amp to reproduce the empty-input bug, fix it and run the regression test.

## Optional Astra advice

When a second opinion could change a decision, [review and authorize one question](skills/amp/SKILL.md#optional-astra-advice). Run `amp route` to check which provider AMP will use.

| `OPENAI_API_KEY` | Provider | Inputs |
| --- | --- | --- |
| Configured | OpenAI API | Text, PNG, JPEG |
| Absent | Codex subscription | Text, PNG, JPEG, WAV |

An invalid key or failed request ends the consultation. AMP never retries or switches providers after an error.

[Try it offline](setup/README.md#try-it-offline) · [Workflow comparison](docs/research/2027-01-01-single-agent.md) · [Changelog](CHANGELOG.md) · [License](LICENSE) · [Notices](NOTICE.md)
