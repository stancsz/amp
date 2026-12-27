# Architecture

The caller decides when to ask for advice, what evidence to share and how to verify the result. The Rust CLI handles validation, dispatch and reporting. Callers integrate through the [CLI contracts](CONTRACTS.md). The Rust modules are private.

## Request lifecycle

`amp validate` checks inputs offline. It never contacts a provider. The diagram shows a separate `amp run` invocation, with Luna as the caller. All four operations (`ask`, `decide`, `improve` and `prompt`) follow this path.

```mermaid
sequenceDiagram
    participant L as Luna
    participant A as amp CLI
    participant P as Provider
    L->>A: Run one request with selected evidence
    A->>A: Check inputs, profile and provider capabilities
    alt A check fails
        A-->>L: Rejection and receipt (0 calls)
    else All checks pass
        A->>P: Send one request
        P-->>A: Answer or status
        A->>A: Validate the answer or classify the outcome
        A-->>L: Result and receipt (1 call)
    end
```

### Before dispatch

The CLI validates the request, resolves the [profile](CONFIGURATION.md) and loads any [attachments](ATTACHMENTS.md). If the caller supplies `--review-sha256`, the request, profile and attachments must match the reviewed inputs. The selected adapter checks whether it can enforce the requested limits. A failed check stops the run before the provider receives anything.

### Provider boundary

The default build includes a fake provider for offline tests. Each [provider adapter](PROVIDERS.md) declares its capabilities and manages its own deadline and credentials. Adapters must never forward native sign-in credentials to custom endpoints.

Sending consumes the provider instance. The CLI never retries automatically or switches providers. The one-call limit applies to a single invocation. Separate runs can send the same request again.

### Results and verification

The CLI checks each answer against the original request and includes the outcome and dispatch count in the [receipt](TELEMETRY.md). An invalid answer or interrupted response is `incomplete`. A timeout after dispatch is `uncertain` because the provider may have processed the request.

The caller applies useful advice and verifies the work independently. The CLI runs without a daemon, inherits no conversation history and loads no skills or shared memory. It does not execute tools suggested by a provider. Research harnesses use the same CLI to compare consultations with runs that skip the provider.

## Compatibility

Keep released examples and expected behavior under tests/fixtures. Generate the four draft 2020-12 schemas from typed contracts and cross-field rules with `BABYASTRA_GENERATE_SCHEMAS=1 cargo test --locked --offline published_schemas` in a development shell. Unset the variable and rerun the suite. Review the schema diff alongside independent fixtures. CI compares generated schemas byte for byte.

To refresh dependencies, use Cargo's locked vendor workflow on a connected development machine, retain upstream licenses and checksum files, and verify a fresh checkout with an empty Cargo home. Vendored bytes are exempt from newline conversion.
