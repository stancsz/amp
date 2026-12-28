# Providers

Research Preview 1 is offline. On main, build with the **codex** feature to opt into an experimental direct adapter, or **ollama** to opt into a local inference adapter. The fake provider remains available in either build. Provider selection requires a CLI flag on every consultation. Nothing loads a skill, reads a session transcript, invokes tools or escalates to a paid API endpoint.

The Ollama adapter supports only `qwen3.5:4b` and `gemma4:e4b`, and requires an explicit `--model`. It sends a single request to the fixed loopback URL `http://127.0.0.1:11434/api/chat`, disables proxy discovery and redirects, and does not execute model-proposed tools. Text and image attachments are supported; audio is rejected. It uses Ollama's native chat API so the configured context target is passed as `num_ctx`. Live inference is opt-in and must not run in CI. Example: `cargo run --locked --offline --features ollama -- run --provider ollama --model qwen3.5:4b --request examples/decision.json`.

The Codex adapter reads the existing file-backed ChatGPT session under CODEX_HOME or the user's .codex directory. It uses a fixed HTTPS Codex Responses destination with redirects and proxy discovery disabled. No custom URL, general API key, background refresh or fallback is supported. It cannot use a keyring-only login. Restore a missing or expired sign-in through Codex itself. Do not copy credentials into this repository.

The experimental `openai-api` adapter is a separate, explicitly selected provider, enabled with `--features openai-api`. It reads only `OPENAI_API_KEY` and sends one streaming Responses request to the fixed `https://api.openai.com/v1/responses` endpoint. It does not read Codex sign-in, accept a custom endpoint, or fall back between credential types. API calls are billed through the API organization separately from ChatGPT/Codex subscription usage. The provider supports gpt-6.3-astra, gpt-6.2-astra and gpt-6-luna, including image input, and preserves token counts when the API returns them. A local 401 is reported as `provider_authentication_failed`. One Luna smoke in Experiment053 did not complete because the configured API key was rejected; the direct API path still needs a fresh successful run before its latency or billing is known. Live inference stays out of CI.

Model availability depends on the account. The pilot established WAV input on gpt-6.3-astra. Other models are rejected locally for WAV. The client requests a single contribution with tools disabled and storage disabled. It checks for a completed response, normalizes the contribution and validates it against the operation. Service errors, malformed output, network uncertainty and deadline expiry are distinct from completed contributions. Receipts preserve unknown usage as null.

[Attachment and build guide](ATTACHMENTS.md) · [Synthetic checks](../archive/DEVELOPMENT.md)

## Future adapters

Custom OpenAI-compatible and Claude endpoints require distinct credentials, isolated destinations and separate contract tests. Never forward subscription credentials to them.
