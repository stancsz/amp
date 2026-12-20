# CLI contracts v1

```sh
amp --help
amp run --help
amp --version
amp config resolve --profile compact-v1 --operation improve
amp validate --request tests/fixtures/decide.json
amp run --request tests/fixtures/decide.json --provider fake --receipt-file events.jsonl
amp decide "Choose" --options A,B,C --why --provider fake --json
```

Help exits successfully with local, human-readable usage. Use `-h`, `help`, or a command followed by `--help` for command-specific details. Help never reads a request or dispatches a provider.

Use `--request -` for one UTF-8 document from stdin. Run emits JSON. Decide uses plain text unless given --json. Its comma-separated labels serve as both IDs and descriptions. Use run for distinct descriptions. Config returns the resolved profile. Validate returns schema_version, valid and operation. Inspection errors return schema_version, rejected status and code. Inspection never dispatches or persists receipts.

## Reviewed runs

The skill requires these checks. Existing standalone commands remain available. Use a trusted private directory and a stable task ID. Review every input first. This offline example uses the fake provider and a fresh **test** marker.

```sh
amp validate --request request.json --model gpt-6.3-astra --review
amp run --request request.json --provider fake --model gpt-6.3-astra --review-sha256 HASH --once test.once
```

Replace HASH with the local `review_sha256` from validation. Check the returned `model`. The fingerprint binds the parsed request, resolved profile and ordered raw and prepared attachment contents. A mismatch returns `review_mismatch` with zero dispatches. Inspect changes before revalidating. Keep fingerprints private. They are absent from provider inputs, receipts, task journals and telemetry.

With `--review-sha256`, Codex requires an explicit Astra `--model` and a matching served model for a completed contribution. Use `ask` for a diagnostic explanation. A Codex `decide` response has one ID line and, only with `why`, one reason line.

`--once FILE` creates and flushes an exclusive intent marker containing the receipt ID after local checks and before dispatch. Any existing marker blocks another attempt. Keep one dedicated path per task across restarts. Never use a test marker for real work. The CLI cannot detect another path or an unrelated unguarded invocation. For [journal integration](reference/CONTINUITY.md), add `--journal JOURNAL`. A failed post-dispatch journal write preserves the original outcome and returns exit 8.

## Input

See [request v1](../schemas/request-v1.json) and the [decision fixture](../tests/fixtures/decide.json). Every operation requires schema_version 1, operation, goal and payload. Evidence and constraints are optional arrays of nonblank strings.

| Operation | Payload | Successful contribution |
|---|---|---|
| decide | options array of id and text objects, optional why boolean | selection with a submitted option_id and why only if requested |
| improve | draft string | correction with text, or pass |
| ask | empty object, question in goal | insight with text |
| prompt | task string | brief with text |

The parser rejects input over 1 MiB, container depth over 32, invalid UTF-8, duplicate keys, unknown fields and unsupported versions. Semantic checks reject blank or NUL-containing content, fewer than two options, duplicate IDs or repeated trimmed descriptions. IDs use 1–64 ASCII letters, digits, underscores or hyphens. OTHER, PASS, INSUFFICIENT and ABSTAIN are reserved. Abstention is a status. A selection must belong to the original request.

## Output

[Response v1](../schemas/response-v1.json) embeds a [receipt](TELEMETRY.md). Request and receipt IDs are opaque and equal for one invocation. Only completed can carry a contribution. The command emits one JSON document to stdout in structured mode. Diagnostics go to stderr. Check status and exit code before using the result.

| Exit | Status or condition |
|---|---|
| 0 | completed or successful inspection |
| 2 | insufficient evidence |
| 3 | abstained |
| 4 | rejected before dispatch |
| 5 | failed, confirmed provider failure |
| 6 | incomplete, interrupted or invalid response |
| 7 | uncertain, timeout after dispatch |
| 8 | receipt persistence failed, original outcome retained |
| 9 | structured stdout write failed |

Use --provider fake for offline runs. Main also supports [explicit attachments and optional Codex](ATTACHMENTS.md). The default fixture selects the first option, or the third if context is at most 400 and there are at least three choices. Other synthetic fixtures use --fixture with pass, insufficient, abstained, interrupted, timeout, failed, malformed or invented. Pass only succeeds on improve. An unsupported fixture is rejected. No failure triggers a second call.

## Evolution

Each contract has its own major version independently of binary and profile revisions. Producers reject unknown input fields. Consumers must tolerate new optional output fields. New mandatory fields, removed fields, changed meanings or new outcomes require a new major version. Retain released fixtures when adding a version. Schemas cover structure. Duplicate keys, byte bounds, cross-document membership and identity checks also require the runtime and contract suite.
