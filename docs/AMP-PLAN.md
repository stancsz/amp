# amp: baby astra

Rename and integration checklist · 2026-12-20

## One invocation

Install one directory, `skills/amp/`. Its only discoverable SKILL.md declares `name: amp`. Use `$amp` in Codex. Use the exact lowercase brand **amp: baby astra** in the skill heading, quoted YAML description, both README titles, and the installation guide. Check that discovery shows the short name and preserves the brand wherever descriptions are visible.

Every invocation considers the full set together. Replace “pick one” and “do not chain skills” with one coordinated pass. The caller never selects a specialty. Read all guidance, evaluate every applicability check, combine all applicable work, and return one answer. Missing evidence stays missing. Never capture media, transmit data or run a helper merely because it exists.

| Capability | Check on every invocation |
| --- | --- |
| General | What decision could change, and can local evidence settle it? |
| Product | Which user promise or tradeoff matters? |
| Engineering | What test would distinguish competing explanations? |
| Recovery | Is progress stalled, blocked or continuing? |
| Visual and video | What do supplied pixels or frames establish? |
| Audio | What can timing or listening establish? |
| Teaching | Would an example and a fresh transfer test help? |

For example, `$amp why does the tutorial feel out of sync?` should combine frame and audio timing, check the user-visible requirement, propose a regression test, and consider prior failed fixes and learner needs. With no recording, identify the missing evidence. Never claim to have watched or heard it.

## Implementation order

1. Freeze offline examples and expected outcomes for all seven existing skills. Add a mixed audio/video case, a text-only case and a locally resolved case. Record which checks ran and why each was applied or skipped in test fixtures.
2. Move the six specialist guides under `skills/amp/references/` as internal Markdown. Keep general guidance in SKILL.md. Include video guidance and both helpers (`scripts/grid.py`, `scripts/recovery_gate.py`). Repair relative links. Require a coverage test comparing the bundled guides against the entry point so new subskills cannot silently disappear.
3. Have the host synthesize one local result or one validated request using the existing operations. Preserve zero calls when local checks suffice, at most one authorized dispatch, and no automatic retries. Keep the Rust CLI standalone. Do not add a skill scanner or change credentials, receipts, schemas, provider selection or `BABY_ASTRA_*`. Keep `babyastra` as the executable to avoid overlap with the [Amp CLI](https://ampcode.com/docs/cli).
4. Update both READMEs, skills guide, active docs, examples and project instructions. Distinguish skill invocations from shell commands. Preserve repository URLs, legal attribution, historical releases and hash-checked research. Review global instructions separately during local migration.
5. Adapt tests/starters.py to install only amp in isolation and exercise every guide. Update tests/grid.py and recovery helper paths. Validate all sample packets offline. Check exact brand casing and YAML parsing, one visible entry, complete coverage, mixed-case synthesis and zero unintended dispatches. Run cargo fmt --check, cargo clippy --offline --locked --all-targets -- -D warnings, cargo test --offline --locked, python tests/archive.py and the updated Python suites. No live inference in CI.
6. Stage in a clean host profile. Verify fresh-session discovery and real invocation with an offline fixture. Check for an existing amp skill before installing. Back up prior installations and instruction references, switch them together, then verify only amp appears for this family. Restore backups if discovery, helper resolution or coverage fails. Leave unrelated skills and global hooks untouched.

## Delivery boundary

Acceptance requires that one installation and one invocation exercise the whole family without requiring specialist commands, with the checks above passing.
