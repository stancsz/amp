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

## Verification
- Verify affected behavior locally in proportion to risk.
- Follow tests/local_ci.py for comprehensive checks.
- Never run live inference in CI. Report failures and unverified environments.

## Boundaries
- Never access Skydive or its private or runtime interfaces. Follow the [comparison policy](docs/comparisons.md).
- Publish, deploy or push only with authorization.
