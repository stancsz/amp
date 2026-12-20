# Reliable Execution · v0.2 development

These local commands use a separate JSON input from consultation v1. They never consult a provider or write receipts. Use `--request FILE` or `--request -` for UTF-8 stdin, up to 1 MiB. Examples use a POSIX shell or PowerShell from the repository root after installation.

## Verify a file

```sh
echo '{"expected_path":"Cargo.toml","observed_path":"./Cargo.toml"}' | amp verify artifact --request -
```

Both paths must resolve to the same canonical regular file. Supply `expected_sha256` as 64 hexadecimal digits from an independent build record to verify the version. Without it, a match proves path identity only. Successful reads return the observed SHA-256. A running program requires a separately observed process path. Recheck after replacement.

## Verify captured tests

```sh
echo '{"runner":"unittest","exit_code":0,"output":"Ran 2 tests in 0.012s\n\nOK (skipped=1)"}' | amp verify tests --request -
```

Use complete plain text from a single trusted run, including stderr, and the actual process exit code. The example is synthetic. The verifier does not execute tests or authenticate logs.

- `cargo` sums passed tests across standard Rust test summaries. Empty suites are permitted alongside executed tests. Ignored, measured and filtered tests do not count.
- `unittest` accepts one standard English summary with OK and optional skipped count. Skipped tests do not count. Other status formats require separate review.

Both verifiers print JSON with status and reason. Exit 0 means verified, 1 means failed or insufficient evidence, and 2 means invalid input. A positive count alone cannot establish that a specific test ran.

## Guard local execution

```sh
echo '{"preflight":["amp","verify","artifact","--request","identity.json"],"broad":["cargo","test","--offline","--locked"]}' | amp guard --request - --timeout 60
```

Create `identity.json` with the artifact request for the actual prerequisite first. Use only trusted commands approved for the current task. The guard executes each argument array in the current directory with inherited environment, closed stdin and streamed stdout and stderr. It launches the second command only after the first exits zero. It cannot evaluate the relevance of the prerequisite or prevent direct calls.

Each child has a separate timeout in seconds (default 60). Timeout terminates the direct child only. Reconcile remaining descendants before retrying. Invalid requests exit 2, timeout 124 and process errors 126. Other child exit codes in 0–255 pass through, with signal termination and out-of-range codes mapped to 1. Stage diagnostics go to stderr. The legacy Python adapter forwards stdin and the timeout to the CLI on PATH.
