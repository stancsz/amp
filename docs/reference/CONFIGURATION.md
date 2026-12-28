# Profiles

Use `amp config resolve --operation decide --profile compact-v1` to inspect the effective [profile v1](../../schemas/profile-v1.json). The CLI embeds default-v1, compact-v1 and full-evidence-v1. They target 800, 400 and 1600 context tokens respectively. No directory discovery or .env loading occurs.

Pass an explicit .toml path to use a custom profile. Copy a built-in TOML file, choose a distinct public name and increment revision whenever settings change. Maximum file size is 64 KiB. Unknown keys, missing values, unknown names and unsupported versions fail closed. Profile names appear in receipts. Use lowercase ASCII letters, digits and hyphens only, up to 48 characters. Keep credentials and paths out of labels.

Precedence runs from CLI flags to operation-specific environment variables, global environment variables, selected profile, then built-in defaults. For example, --context overrides BABY_ASTRA_DECIDE_CONTEXT which overrides BABY_ASTRA_CONTEXT. The same rule applies to --profile. Use uppercase underscores for environment names. All numeric targets are positive integers.

| Flag | Default | Maximum or choices |
|---|---|---|
| --model | gpt-6.3-astra | gpt-6.3-astra, gpt-6.2-astra, gpt-6.2-sol, gpt-6-luna, fake, qwen3.5:4b, gemma4:e4b |
| --effort | low | low, medium, high |
| --context | 800 | 65536 |
| --answer | 100 | 8192 |
| --edit-words | 25 | 2048 |
| --prompt-tokens | 250 | 8192 |
| --timeout-ms | 30000 | 120000 |

For the skill, inspect the actual operation with `amp config resolve --operation ask` (substitute the operation in use). Pin the authorized Astra model on both [review and dispatch](CONTRACTS.md). Standalone callers may still select Luna for text.

Token and word settings are soft targets. The optional Codex build enforces a global request deadline. The context target guides callers and does not truncate packets. There is no exact local tokenizer. An explicit --hard-tokens requirement is rejected as unsupported. Only an explicit CLI --provider fake permits a synthetic dispatch. Live subscription use on main requires --provider codex and the codex feature. Local inference requires --provider ollama, the ollama feature, an explicit supported model, and a local Ollama server.
