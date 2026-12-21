# Reliable Execution · v0.2 development

These local commands use a separate JSON input from consultation v1. They never consult a provider or write receipts. Use `--request FILE` or `--request -` for UTF-8 stdin, up to 1 MiB. Examples use a POSIX shell or PowerShell from the repository root after installation.

## Select one verifiable bet

Luna supplies evidence. Amp selects one next bet offline. Run the workspace helper
with the same task ID and `--checkpoint` on resume, after each result or failure,
and before delivery. It reads unique Outcomes labels from SCRATCH.md and sends
the following shape to `amp verify outcomes --request -`. Keep the two maps in
private candidates.json and evidence.json beside the notes. No journal is required.

```json
{
  "expected": ["CSV", "Report"],
  "candidates": {
    "CSV": {"benefit":80,"effort":4,"basis":"80 requests need CSV","check":"Compare reopened rows with source"},
    "Report":{"benefit":20,"effort":16,"basis":"20 requests need print","check":"Inspect the final printed label"}
  },
  "evidence": {}
}
```

Exit 1 reports open labels in `reopen`. Amp ranks ready bets by benefit per
minute including verification, breaking ties in request order. Mark dependency
or user constraints with `blocked: true`. The example selects CSV alone.
Estimated shares are [selected, remaining total], including blocked work.
Missing inputs suppress the 20/80 claim. Estimates never prove realized benefit.
If the selected bet exceeds 20 minutes, `priority.split` replaces the selection.
Keep that parent blocked, split into smaller checked outcomes and reserve a
separate end-to-end parent check. Avoid counting the same benefit twice.

After one bet, record actual observations, update the remaining estimates and
rerun. For a checked label supply inspected, observed and why strings plus a
files map of absolute paths to SHA-256 digests at inspection. Include dependencies.
For mutable state or a judgment without files, supply a recheck rule and pass
`--inspected-now LABEL` only after checking it again (CLI array `inspected_now`).
These are Luna's attestations. Rust checks completeness and file contents.
Unchecked rows always reopen. Exit 0 covers the listed evidence only. Exit 2
means the request or checkpoint needs repair. Compare with the user's request
separately to catch omitted labels.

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

With amp 0.3, pass a nonempty `expected_tests` array to require exact passing names.
For Cargo use the name between `test ` and ` ... ok`. For verbose unittest use the
full label before ` ... ok`, including the parenthesized path. The verifier checks
that verbose pass lines account for every counted pass. Use one trusted invocation.
Omitting this field keeps count-only behavior. A named check works as the preflight
for the guard below. Record its outcome in a [local handoff](CONTINUITY.md).

For skill checks on named Cargo tests, select one package and target, e.g.
`cargo test --offline -p selection --test required -- export --exact`. Include
`"single_suite":true` and `"expected_tests":["export"]` in the verifier request.
Multiple Cargo summaries then fail with `multiple_suites`. Confirm the target
from the invocation independently. Omitting the flag retains aggregate behavior,
which can match the same test name in another target.

Both verifiers print JSON with status and reason. Exit 0 means verified, 1 means failed or insufficient evidence, and 2 means invalid input. A positive count alone cannot establish that a specific test ran.

## Guard local execution

```sh
echo '{"preflight":["amp","verify","artifact","--request","identity.json"],"broad":["cargo","test","--offline","--locked"]}' | amp guard --request - --timeout 60
```

Create `identity.json` with the artifact request for the actual prerequisite first. Use only trusted commands approved for the current task. The guard executes each argument array in the current directory with inherited environment, closed stdin and streamed stdout and stderr. It launches the second command only after the first exits zero. It cannot evaluate the relevance of the prerequisite or prevent direct calls.

Each child has a separate timeout in seconds (default 60). Timeout terminates the direct child only. Reconcile remaining descendants before retrying. Invalid requests exit 2, timeout 124 and process errors 126. Other child exit codes in 0–255 pass through, with signal termination and out-of-range codes mapped to 1. Stage diagnostics go to stderr. The legacy Python adapter forwards stdin and the timeout to the CLI on PATH.
