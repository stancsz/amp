# AMP

AMP exists to amplify intelligence.

## Research
- Pursue advances in reasoning, learning, reliability, efficiency and human outcomes.
- Challenge established assumptions and explore competing approaches.
- Seek evidence that could overturn the preferred explanation.
- Evaluate improvements against meaningful baselines and real-world outcomes.
- Make experiments reproducible. Report limitations and negative results.
- Preserve historical evidence. Date new studies and translate validated discoveries into engineering improvements.

## Engineering
- Keep the Rust CLI standalone and preserve the one-request boundary.
- Isolate subscription credentials from custom endpoints.
- Maintain one discoverable entry per skill.
- Use `cargo clean` for Rust build cleanup. Never delete directories by the name `target` alone. Preserve the vendored source files in `vendor/cc/src/target/` (`apple.rs`, `generated.rs`, `llvm.rs`, and `parser.rs`).

## Verification before committing or finalizing
Run these checks from the repository root on the final changes. Use the [contributor prerequisites](CONTRIBUTING.md) and MSVC on Windows. Never run live inference in CI.

1. Run `python -B tests/local_ci.py`. Confirm Rust tests actually passed, the contracts, review, solo, install and telemetry suites ran, and the command exited successfully with `Offline checks passed.` Check the changed behavior directly if the suite misses it.
2. Build with `cargo build --release --locked --offline`. Install into a fresh disposable home with `python -B tools/install.py --home <temp-home>`. Repeat with the same home and `--upgrade` and confirm no changes. Keep the user's installation untouched.
3. For AMP and each companion listed in the [installation guide](setup/README.md), verify exactly one `SKILL.md` under `<temp-home>/.agents/skills/<name>/` matching `skills/<name>/SKILL.md`. Check that AMP's companion skill links resolve there.
4. Run `--version` and the [offline example](setup/README.md#try-it-offline) using `<temp-home>/.cargo/bin/amp` (`amp.exe` on Windows) and a fresh marker in the disposable home. Require a synthetic receipt with one dispatch and rejection of marker reuse.

Before committing, resolve failures and rerun affected checks after edits. Before finalizing, review Git status and the diff, confirm the checks cover the delivered revision, and report results, blockers and unverified environments.

## Boundaries
- Never access Skydive or its private or runtime interfaces. Follow the [comparison policy](docs/comparisons.md).
- Publish, deploy or push only with authorization.
