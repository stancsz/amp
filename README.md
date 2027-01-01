# AMP

[简体中文](README.zh-CN.md) · [Install or upgrade](setup/README.md) · [Skill](skills/amp/SKILL.md) · [Contributing](CONTRIBUTING.md)

AMP helps one agent finish a task and check the result. The agent investigates, makes the change, runs relevant checks and reports what remains uncertain. Everyday work needs no AMP command, provider account, journal or background process.

For example, ask **“Use $amp to fix the empty-input regression and verify the public API still works.”** The agent should reproduce the failure, fix it and run the affected tests. If work pauses, save a short private note with the goal, last verified revision and checks, remaining constraints and next check. On resume, inspect the working tree and rerun checks affected by changes.

## Optional expert advice

The standalone Rust CLI can send one reviewed question to Astra. Ask only when the answer could change a decision. The agent remains responsible for checking the advice.

| Local configuration | Selected route | Accepted input |
| --- | --- | --- |
| `OPENAI_API_KEY` present and validly formatted | OpenAI API | Text, PNG, JPEG |
| `OPENAI_API_KEY` absent | Codex subscription | Text, PNG, JPEG, WAV |
| Explicit `--provider fake` | Offline simulation | Test inputs, synthetic result |

An empty or malformed key stops consultation. A rejected key, rate limit, timeout or failed response ends the attempt. Audio on the API route is rejected before sending. AMP never drops files, retries or changes providers after a failure. Continue locally when advice is unavailable and disclose any remaining uncertainty.

### Try it offline

After [installation](setup/README.md), run this PowerShell example from the repository root. It uses a synthetic visual cue and does not need credentials.

```powershell
$cue = "docs/research/2026-12-19-initial-pilot/fixtures/visual/cue.png"
$review = amp validate --provider fake --review --request examples/media.json --attach $cue | ConvertFrom-Json
$review
$marker = Join-Path $HOME (".amp-" + [guid]::NewGuid() + ".once")
amp run --provider fake --request examples/media.json --attach $cue --review-sha256 $review.review_sha256 --once $marker
```

The receipt should show `synthetic: true` and `dispatch_count: 1`. Reusing the marker is rejected. Keep it separate from recovery notes.

### Review a live question

1. Run `amp route` to inspect local selection. This command sends nothing and does not confirm account access. Live requests use `gpt-6.3-astra` with medium reasoning.
2. Follow the [request example](examples/media.json) and [schema](schemas/request-v1.json). For `ask`, give the objective, proposed approach and unresolved question on separately labeled lines. Include distinct evidence and constraints.
3. Set `AMP_SOURCE_REVISION` to identify the exact state under review. Read the complete request and files. Run `amp validate --review --request question.json`, adding one `--attach FILE` per attachment. Confirm the provider, model and attachment list. Plain `validate` checks structure only.
4. Obtain permission for the selected provider and material. Set `AMP_AUTHORIZED_PROVIDER` to `openai-api` or `codex` for this invocation only. Run `amp run --request question.json --review-sha256 DIGEST --once PRIVATE_MARKER` with the same attachments in the same order. Use a fresh private path for each new consultation. A changed route, revision, question or attachment requires a fresh review.
5. Check the [receipt](schemas/receipt-v1.json), served model and [response](schemas/response-v1.json). Only a completed, non-synthetic response can provide expert advice. Keep the marker even if interrupted. Never repeat a possibly dispatched question.

Attach up to four regular local files, each at most 8 MiB, with an 8 MiB combined limit after preparation. UTF-8 text attachments share 64 KiB. PNG and JPEG images are resized when needed. Codex accepts up to 15 seconds total of 16-bit PCM WAV, mono or stereo, 8–48 kHz. Review private material before submission. AMP does not automatically archive consultations or collect telemetry.

## Evidence and maintenance

Run `python -B tests/local_ci.py` for [offline verification](CONTRIBUTING.md). The [single-agent comparison](docs/research/2027-01-01-single-agent.md) records the before and after fixtures. Historical studies and experiments refer to earlier releases. Use [the pre-cut revision](https://github.com/stancsz/amp/tree/e8977cb21f45be45e9b742af7ed67d35e66e23b3) for the previous toolchain.

[License](LICENSE) · [Materials and permissions](NOTICE.md) · [Security](SECURITY.md)
