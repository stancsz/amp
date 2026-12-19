# Providers

Research Preview 1 is offline. On main, build with the **codex** feature to opt into an experimental direct adapter. The fake provider remains available in either build. Provider selection requires a CLI flag on every consultation. Nothing loads a skill, reads a session transcript, invokes tools or escalates to a paid API endpoint.

The Codex adapter reads the existing file-backed ChatGPT session under CODEX_HOME or the user's .codex directory. It uses a fixed HTTPS Codex Responses destination with redirects and proxy discovery disabled. No custom URL, general API key, background refresh or fallback is supported. It cannot use a keyring-only login. Restore a missing or expired sign-in through Codex itself. Do not copy credentials into this repository.

Model availability depends on the account. The pilot established WAV input on gpt-6.3-astra. Other models are rejected locally for WAV. The client requests a single contribution with tools disabled and storage disabled. It checks for a completed response, normalizes the contribution and validates it against the operation. Service errors, malformed output, network uncertainty and deadline expiry are distinct from completed contributions. Receipts preserve unknown usage as null.

[Attachment and build guide](ATTACHMENTS.md) · [Synthetic checks](DEVELOPMENT.md)

## Future adapters

Custom OpenAI-compatible and Claude endpoints require distinct credentials, isolated destinations and separate contract tests. Never forward subscription credentials to them.
