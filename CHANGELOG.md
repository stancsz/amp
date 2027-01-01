# Changelog

## 0.4.0 - Single-agent AMP

- One agent owns the work. Routine verification needs no journal, background hooks or coordinator. Save a short private note only for recovery.
- Keep optional reviewed Astra consultations. Prefer the OpenAI API and select Codex only when the key is absent. Failed requests never retry. Both routes accept text and images. WAV requires Codex.
- Remove Swarm, Watch, thread guards, automatic consultations, tier and endpoint selection, telemetry, archives and SQLite from the runtime.
- Use the [one-time upgrade](setup/README.md) to back up the old bundle, remove recognized hooks and install the standalone CLI and one skill. Personal instructions stay unchanged.

## Historical development notes

The following entries describe earlier revisions. See the [previous tree](https://github.com/stancsz/amp/tree/e8977cb21f45be45e9b742af7ed67d35e66e23b3) for retired paths.

- Added opt-in reviewed runs, single-use dispatch markers and journal recovery for the [amp skill](https://github.com/stancsz/amp/blob/e8977cb21f45be45e9b742af7ed67d35e66e23b3/skills/README.md).
- Added single-suite Cargo verification and invalidation of stale evidence behind rejections and blockers.

### v0.2 — Reliable Execution (in development)

- The CLI is now `amp`. Update scripts before removing the old executable.
- Native artifact and test verification, plus guarded local command execution. [Command reference](docs/reference/EXECUTION.md).
- One amp skill with seven guides. The Python recovery wrapper now requires the matching CLI on PATH.

Earlier preview work includes local attachments, video contact sheets, opt-in Codex consultations and a matched evaluator. [Development evidence](docs/archive/DEVELOPMENT.md).

## 0.1.0-preview.1 · Research Preview 1

- Replay 40 archived tasks with standard Python and inspect six studies.
- Validate v1 requests, compare three profiles and inspect privacy-conscious receipts in the offline Rust CLI.
- Try the One Hint Challenge in English or Chinese. Proposals and negative results are welcome.

Source distribution only. The synthetic provider tests contract behavior. Live model access, prebuilt executables and automatic routing are outside this preview.
