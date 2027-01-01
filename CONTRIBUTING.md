# Contributing to AMP

Keep routine work local and owned by one agent. Keep one discoverable skill and a standalone Rust binary. Changes to expert advice must preserve review, explicit provider authorization, credential isolation and the one-request limit.

## Verify locally

Use a current stable Rust toolchain with rustfmt, Clippy and a native linker, plus Python 3.10 or newer with `jsonschema` 4.18 or newer. Use the MSVC toolchain on Windows. From the checkout, run the full offline suite.

```sh
python -B tests/local_ci.py
```

The suite checks formatting, the vendored dependency graph, linting, build, Rust tests, JSON contracts, review and marker handling, workflow fixtures and installation in disposable homes. The HTTP tests use local loopback servers. Never run live inference in CI. Confirm that tests actually executed and report skipped environments.

For a focused pass after `cargo build --locked --offline`, run `python -B tests/review.py`, `python -B tests/solo.py` or `python -B tests/install.py`. Use `python -B tests/contracts.py --schemas` for independent schema checks. Keep [generated schemas](schemas) consistent with [the Rust types](src/contract.rs).

## Evidence

Include the starting failure, change, checks and remaining limits in a pull request. Use synthetic fixtures and remove private data. Date new studies, retain negative findings and preserve historical records. Use the revision recorded in each study when reproducing old experiments. Follow the [comparison policy](docs/comparisons.md) and [security policy](SECURITY.md).
