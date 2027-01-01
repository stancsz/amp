# AMP

[Install or upgrade](setup/README.md) · [简体中文](README.zh-CN.md) · [Contributing](CONTRIBUTING.md)

AMP gives one agent responsibility for investigating a task, making the change and verifying the result. Routine work needs no AMP commands or account.

> Use $amp to reproduce the empty-input bug, fix it and run the regression test.

## Task telemetry

Continuous Improvement checks project learnings before substantive work and records meaningful outcomes at completion. The agent chooses what to record. There is no background monitor or upload by the CLI. Use only non-sensitive summaries.

- **Telemetry** records a topic, outcome and UTC timestamp.
- **Evidence** describes the actual check or feedback supporting that outcome.
- **Learnings** are optional lessons the agent rechecks against current conditions. A newer result without a lesson suspends earlier advice for that topic.

Run these commands inside the project. Each list shows up to 20 recent records. Omit the topic for all topics.

~~~sh
echo '{"topic":"search","outcome":"success","evidence":"All 18 queries passed","learning":"Include archived notes in the search index."}' | amp telemetry record -
amp telemetry history search
amp learnings
amp telemetry forget 1
~~~

Use a lowercase topic with letters, digits and hyphens (1–64 characters). Outcomes are success, failure or inconclusive. Omit the learning for inconclusive results. Forget removes the specified project record and may expose the previous lesson again.

AMP stores plain text in `~/.amp/telemetry.sqlite3`, separate from older data. Project scope is a hash of the nearest Git root path or the current directory outside Git. Moving a checkout starts a new scope. Set `AMP_TELEMETRY_DIR` to an absolute private directory to relocate storage or `AMP_TELEMETRY=off` to disable reads and writes. Removing the database with AMP stopped clears all projects. These records do not change global skills or train a model.

## Optional Astra advice

When a second opinion could change a decision, [review and authorize one question](skills/amp/SKILL.md#optional-astra-advice). Run `amp route` to check which provider AMP will use.

| `OPENAI_API_KEY` | Provider | Inputs |
| --- | --- | --- |
| Configured | OpenAI API | Text, PNG, JPEG |
| Absent | Codex subscription | Text, PNG, JPEG, WAV |

An invalid key or failed request ends the consultation. AMP never retries or switches providers after an error.

[Try it offline](setup/README.md#try-it-offline) · [Workflow comparison](docs/research/2027-01-01-single-agent.md) · [Changelog](CHANGELOG.md) · [License](LICENSE) · [Notices](NOTICE.md)
