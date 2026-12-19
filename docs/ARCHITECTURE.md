# Architecture

One invocation resolves to zero or one provider dispatch. A typed wire request becomes a validated request only after structural and semantic checks. Profile resolution and capability checks precede dispatch. Sending consumes the provider instance. The result is validated against the original request before the CLI emits a response and receipt.

All four text operations share the same path. Rust modules are private. The [CLI contracts](CONTRACTS.md) are the integration boundary. No automatic retry, fallback, inherited context, tool execution, daemon, memory or skill loading. Separate invocations have no shared exactly-once guarantee.

| Owner | Responsibilities |
|---|---|
| Core | Validation, limits, provider isolation, dispatch, outcome classification, receipts |
| Profile | Explicit measurable settings and answer targets |
| Caller or skill | Whether to ask, decisive evidence, application and independent verification |
| Research harness | Evaluate alternatives against the same public CLI, including no-call controls |

The default build includes the fake provider. The optional [Codex adapter](PROVIDERS.md) uses the same boundary. Every adapter must declare enforceable capabilities, own its deadline and credential scope, reject unsupported hard limits before sending and never forward native sign-in to custom endpoints. Timeout after dispatch is uncertain. Interrupted or invalid output is incomplete. Neither is safe to retry automatically.

## Compatibility

Keep released examples and expected behavior under tests/fixtures. Generate the four draft 2020-12 schemas from typed contracts and cross-field rules with `BABYASTRA_GENERATE_SCHEMAS=1 cargo test --locked --offline published_schemas` in a development shell. Unset the variable and rerun the suite. Review the schema diff alongside independent fixtures. CI compares generated schemas byte for byte.

To refresh dependencies, use Cargo's locked vendor workflow on a connected development machine, retain upstream licenses and checksum files, and verify a fresh checkout with an empty Cargo home. Vendored bytes are exempt from newline conversion.
