# Providers

Both advisor tiers can select `openai-api` independently. Set `AMP_ROUTINE_PROVIDER=openai-api` and `AMP_ROUTINE_MODEL=gpt-6.2-sol`, and `AMP_STRONG_PROVIDER=openai-api` and `AMP_STRONG_MODEL=gpt-6.3-astra` in the process environment or `~/.env`. Set `OPENAI_API_KEY` in the process environment and build with `--features openai-api`. Leave tier `BASE_URL` and `API_KEY` unset. The adapter uses the fixed Responses endpoint and the same model allowlist as explicit API dispatch. Check each route with `amp config resolve --tier routine` and `amp config resolve --tier strong`. These checks do not contact the API or validate credentials. Set `AMP_ROUTINE_MODEL=gpt-6-luna` to choose Luna instead of Sol for routine work.

Research Preview 1 is offline. On main, build with the **codex** feature to opt into an experimental direct adapter, or **ollama** to opt into a local inference adapter. The fake provider remains available in either build. Provider selection requires a CLI flag on every consultation. Nothing loads a skill, reads a session transcript, invokes tools or escalates to a paid API endpoint.

The Ollama adapter supports only `qwen3.5:4b` and `gemma4:e4b`, and requires an explicit `--model`. It sends a single request to the fixed loopback URL `http://127.0.0.1:11434/api/chat`, disables proxy discovery and redirects, and does not execute model-proposed tools. Text and image attachments are supported; audio is rejected. It uses Ollama's native chat API so the configured context target is passed as `num_ctx`. Live inference is opt-in and must not run in CI. Example: `cargo run --locked --offline --features ollama -- run --provider ollama --model qwen3.5:4b --request examples/decision.json`.

The Codex adapter reads the existing file-backed ChatGPT session under CODEX_HOME or the user's .codex directory. It uses a fixed HTTPS Codex Responses destination with redirects and proxy discovery disabled. No custom URL, general API key, background refresh or fallback is supported. It cannot use a keyring-only login. Restore a missing or expired sign-in through Codex itself. Do not copy credentials into this repository.

The experimental `openai-api` adapter is a separate, explicitly selected provider, enabled with `--features openai-api`. It reads only `OPENAI_API_KEY` and sends one streaming Responses request to the fixed `https://api.openai.com/v1/responses` endpoint. It does not read Codex sign-in, accept a custom endpoint, or fall back between credential types. API calls are billed through the API organization separately from ChatGPT/Codex subscription usage. The provider supports gpt-6.3-astra, gpt-6.2-astra, gpt-6.2-sol and gpt-6-luna, including image input, and preserves token counts when the API returns them. A local 401 is reported as `provider_authentication_failed`. One Luna smoke in Experiment053 did not complete because the configured API key was rejected; the direct API path still needs a fresh successful run before its latency or billing is known. Live inference stays out of CI.

Model availability depends on the account. The pilot established WAV input on gpt-6.3-astra. Other models are rejected locally for WAV. The client requests a single contribution with tools disabled and storage disabled. It checks for a completed response, normalizes the contribution and validates it against the operation. Service errors, malformed output, network uncertainty and deadline expiry are distinct from completed contributions. Receipts preserve unknown usage as null.

[Attachment and build guide](ATTACHMENTS.md) · [Synthetic checks](../archive/DEVELOPMENT.md)

## Future adapters

Custom OpenAI-compatible and Claude endpoints require distinct credentials, isolated destinations and separate contract tests. Never forward subscription credentials to them.

## Antigravity CLI with amp-light

Install the official `agy` CLI and sign in interactively with `agy`. AMP launches the signed-in CLI and never reads or copies credentials. The Antigravity SDK has separate authentication requirements and is not used here. The adapter is opt-in and requires a trusted `agy` on PATH.

Build with `cargo build --offline --locked --features antigravity-cli`. Set either or both advisor tiers in PowerShell before running AMP.

~~~powershell
$env:AMP_ROUTINE_PROVIDER = "antigravity-cli"
$env:AMP_ROUTINE_MODEL = "gemini-4-neon-xhigh"
$env:AMP_STRONG_PROVIDER = "antigravity-cli"
$env:AMP_STRONG_MODEL = "gemini-4-neon-xhigh"
amp config resolve --tier routine
amp config resolve --tier strong
~~~

The same settings can be placed in `~/.env`.

~~~dotenv
AMP_ROUTINE_PROVIDER=antigravity-cli
AMP_ROUTINE_MODEL=gemini-4-neon-xhigh
AMP_STRONG_PROVIDER=antigravity-cli
AMP_STRONG_MODEL=gemini-4-neon-xhigh
~~~

Leave tier BASE_URL and API_KEY unset. Model suffixes such as -xhigh take precedence over AMP effort. For a model without an encoded effort suffix, AMP passes the configured low, medium or high effort. Optional tier MAX_INPUT_TOKENS and MAX_OUTPUT_TOKENS settings bound supplied prompt and returned text by UTF-8 bytes, with reported output tokens also checked. These checks cannot cap hidden CLI context or total spend. This configuration changes AMP advisor routing only and leaves Codex model settings unchanged.

The adapter creates a fresh temporary workspace with the amp-light agent, requests plan mode and sandboxing, and verifies the CLI-reported agent and model. It rejects missing agent identity, mismatched models, failed or malformed results and oversized output. Text attachments only are supported. The CLI may expose tool names in its init event even with the custom agent's empty tools list. The reported model is not independent backend verification. Cleanup removes only AMP-created files and empty directories. Additional CLI-created files can leave the workspace behind.

The [local research sample](../research/2026-12-28-agy-light-agent/README.md) recorded 704 input and 51 output tokens for custom Neon XHigh, compared with 21,137 input and 870 output for a previous default-agent sample. Prompts differed and these single samples do not establish typical savings. At the cited $3/M input and $15/M output rates, the custom sample is about $0.002877 and the default sample about $0.076461 in API-equivalent cost. Subscription quota and credit charges cannot be inferred from those estimates. See the research for source links and caveats.

Run offline checks with `cargo fmt --check`, `cargo clippy --offline --locked --all-targets --features antigravity-cli -- -D warnings`, `cargo test --offline --locked --features antigravity-cli` and `python tests/archive.py`. Tests use local fixtures and never invoke live inference.

## Google AI Studio API

The opt-in `gemini-api` provider calls Google's fixed generateContent endpoint using `GEMINI_API_KEY` from the process environment or `~/.env`. API billing and quotas are separate from Antigravity CLI login. No custom endpoint or tier API key is accepted. Google identifies `gemini-4-carbon` as its strongest reasoning model. The supported control is `gemini-3.5-flash-lite`.

Build with `cargo build --offline --locked --features gemini-api`. Set the key in the process environment or `~/.env` and configure either advisor tier. For example, in PowerShell with the key already set.

~~~powershell
$env:AMP_ROUTINE_PROVIDER = "gemini-api"
$env:AMP_ROUTINE_MODEL = "gemini-3.5-flash-lite"
$env:AMP_ROUTINE_EFFORT = "low"
$env:AMP_STRONG_PROVIDER = "gemini-api"
$env:AMP_STRONG_MODEL = "gemini-4-carbon"
$env:AMP_STRONG_EFFORT = "low"
amp config resolve --tier routine
amp config resolve --tier strong
~~~

Equivalent nonsecret settings in `~/.env` are `AMP_ROUTINE_PROVIDER=gemini-api`, `AMP_ROUTINE_MODEL=gemini-3.5-flash-lite`, `AMP_ROUTINE_EFFORT=low`, `AMP_STRONG_PROVIDER=gemini-api`, `AMP_STRONG_MODEL=gemini-4-carbon` and `AMP_STRONG_EFFORT=low`. Gemini models default to low effort when no effort is specified. Explicit effort settings take precedence. Antigravity model IDs with an encoded effort suffix retain that suffix. The process environment takes precedence over `~/.env`. Keep the key out of tier API_KEY settings. Leave tier BASE_URL and API_KEY unset.

Each dispatch sends one request without redirects or automatic fallback. The returned modelVersion must match exactly. The request sets an output allowance with a reserve for thinking. The adapter checks reported thinking tokens against its effort-specific allowance. Thinking level guides allocation and does not independently impose a server-side thinking-token cap. A rejected response may still incur charges. HTTP 429 produces `provider_quota_exceeded` and 401/403 produces `provider_authentication_failed`. Model availability depends on project billing and quota. Text and image attachments are supported. Audio is rejected locally.

Google's [model catalog](https://aistudio.google.com/docs/models/gemini-4-carbon), [thinking guide](https://aistudio.google.com/docs/thinking) and [generateContent reference](https://aistudio.google.com/api-reference/generate-content) describe the model and controls. Run `cargo clippy --offline --locked --all-targets --features gemini-api -- -D warnings` and `cargo test --offline --locked --features gemini-api` for offline checks. CI never invokes live inference.

## Provider switcher

From the repository root, use the Python helper to inspect or update the advisor tiers in `~/.env`.

```powershell
python tools/provider_setup.py list
python tools/provider_setup.py status
python tools/provider_setup.py use gemini-api --dry-run
python tools/provider_setup.py use antigravity-cli --tier strong
python tools/provider_setup.py use codex --tier both
python tools/provider_setup.py use openrouter --tier routine --model minimax/minimax-m4 --effort medium
```

Available presets are `codex`, `openai-api`, `antigravity-cli`, `gemini-api` and `openrouter`. The default tier selection is both. `--model` and `--effort` override the selected preset for each selected tier. The helper changes AMP advisor settings only. It does not change Codex's global model or login. Build with the relevant feature, for example `cargo build --locked --features codex,openai-api,antigravity-cli,gemini-api,openrouter`. Antigravity requires an installed, signed-in `agy` CLI with the amp-light integration. Gemini uses `GEMINI_API_KEY`, OpenRouter uses `OPENROUTER_API_KEY`, and direct OpenAI uses the process `OPENAI_API_KEY`. API billing and quotas are separate from subscription login.

Antigravity model names with an effort suffix such as `-xhigh` already encode effort. To use `--effort`, select a model name without an effort suffix.

Process environment variables override `~/.env`, including empty values. The helper warns when selected tier variables are overridden. Clear those variables in the shell that launches AMP to use the saved settings. On PowerShell, for example, `Remove-Item Env:AMP_ROUTINE_PROVIDER` removes that one override. Check the other tier fields too. The helper masks credentials and endpoints in status output, creates a uniquely named backup beside the file before actual changes, and leaves unrelated entries untouched. Backups may contain credentials, so protect them as you protect `~/.env`. Existing custom tier credentials or base URLs must be moved or cleared explicitly before switching. `--env-file PATH` selects a separate file for testing. Dry runs never write files. No command performs inference.
