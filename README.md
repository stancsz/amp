# ✦ Baby Astra

**Borrow frontier intelligence in its smallest useful form.**

Big brain. Baby context.

**M1 · Offline contract preview.** Try the real validation, configuration and receipt pipeline with a deterministic fake provider. Live inference is unavailable. No credentials are needed.

```sh
cargo build --locked --offline
cargo run --locked --offline -- decide "Which approach?" --options A,B,C,D --provider fake
cargo run --locked --offline -- run --request tests/fixtures/decide.json --profile compact-v1 --provider fake
```

The first command after the build prints A. The last returns a JSON selection of C with one synthetic dispatch. The fixture deliberately uses the resolved context target to expose configuration mistakes. Neither answer is advice.

## Start here

- [CLI and v1 contracts](docs/CONTRACTS.md) · [Settings](docs/CONFIGURATION.md) · [Receipts](docs/TELEMETRY.md)
- [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md) · [Research](docs/research/2026-12-19-initial-pilot/README.md)
- [Skill boundary](skills/baby-astra/SKILL.md) · [Product review example](examples/product-review/SKILL.md)

Use stable Rust 1.89+ and Python 3.10+. Locked Cargo sources and their license files are under `vendor/`. Run `cargo test --locked --offline`, `python tests/contracts.py` and `python tests/archive.py`. Add `--schemas` to the contract suite with Python jsonschema 4.25.1 installed for independent Draft 2020-12 checks.
