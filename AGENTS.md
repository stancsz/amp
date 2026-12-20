# amp

Internal codename: Baby Astra.

Use skills/amp/SKILL.md and all its guides together. Keep one discoverable skill named amp.

Keep the Rust CLI standalone. Respect the one-request boundary and separate subscription credentials from custom endpoints. Preserve historical evidence. Use a new dated folder for new research. Never run live inference in CI.

Before delivery run cargo fmt --check, cargo clippy --offline --locked --all-targets -- -D warnings, cargo test --offline --locked and python tests/archive.py. Keep measured behavior separate from proposed features.
