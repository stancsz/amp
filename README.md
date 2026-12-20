<p align="center">
  <img src="assets/baby-astra.jpg" width="610" alt="amp — a star holding a sleeping moon">
</p>

<h1 align="center">amp</h1>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/stancsz/amp/actions/workflows/ci.yml"><img src="https://github.com/stancsz/amp/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-387457" alt="MIT"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/research-preview%201-6456a6" alt="Research Preview 1"></a>
</p>

**`$amp` brings product, engineering, recovery, visual, video, audio and teaching guidance into one review.**

**Original research question** How far can a smaller AI go with just one hint from a frontier model?

An agent gets stuck. It could try again, run a local check, or ask a stronger model one focused question. The original Baby Astra research studies when that last step earns its cost.

**Research Preview 1** includes real archived experiments and an offline Rust CLI. The [published preview](https://github.com/stancsz/amp/releases/tag/v0.1.0-preview.1) uses synthetic answers only. Replays and the default build need no account.

**New on main** · [Install the unified $amp skill](skills/README.md) · [Attach images, WAV or code](docs/ATTACHMENTS.md) · [Compare matched trials](experiments/README.md)

Local validation is offline. Live answers require a separately enabled Codex build, explicit provider selection and an authorized subscription.

## Replay 40 tasks in a minute

Download and extract the source or clone the repository. From its root, run this with Python 3.10+ and the standard library.

```sh
python -X utf8 docs/research/2026-12-19-r56/replay.py
```

The last line should read `Retrospective self plus syntax correction [2] 38`. The script checks saved observations and recomputes scores. It never runs submitted patches or calls a model.

## The missing bracket

A delayed hint beat a matched retry by one task. On inspection, task 2 was missing a closing JSON bracket. Fixing that locally recovered the same task.

| Workflow | Passes out of 40 | Astra tokens |
|---|---:|---:|
| Luna first attempt | 31 | 0 |
| Luna first retry | 36 | 0 |
| Luna second retry | 37 | 0 |
| Direct Astra | 37 | 28,039 |
| Delayed hint (exploratory) | 38 | 2,294 |
| Second retry with local syntax correction (retrospective) | 38 | 0 |

These workflows used different numbers of attempts. Astra tokens exclude Luna usage. The local correction was identified after seeing the results. This study establishes neither model parity nor billing savings. [Read the study](docs/research/2026-12-19-r56/README.md) · [Browse all experiments](docs/RESEARCH.md)

## v0.2 — Reliable Execution (in development)

The [local Rust commands](docs/reference/EXECUTION.md) verify file identity and captured test results and run a prerequisite before broad QA. They work offline without Python or provider credentials. The [amp workflow](skills/README.md) uses these checks to verify delivery.

## How it works

```text
Caller + skill    Pick a question and decide whether to ask
      ↓
Profile           Set effort and response targets
      ↓
Rust core         Validate → dispatch once → check the result
      ↓
Provider          Fake by default · optional Codex build on main
```

The caller applies the answer and verifies the outcome. The CLI never retries automatically. With current stable Rust and the vendored dependencies, try both profiles offline.

```sh
cargo build --locked --offline
cargo run --locked --offline -- decide "Choose" --options A,B,C --provider fake
cargo run --locked --offline -- run --request tests/fixtures/decide.json --profile compact-v1 --provider fake
```

Expect A, then C in JSON. That difference is deliberate so you can detect a profile that was silently ignored. [CLI contracts](docs/CONTRACTS.md) · [Profiles](docs/CONFIGURATION.md) · [Receipts](docs/TELEMETRY.md)

## Bring one failure

We're looking for **ten fresh cases**. Describe a failure and a way to tell whether it was fixed. A hint that made things worse is especially useful. You can also audit a score or design a paired trial.

[Start with one hint](CONTRIBUTING.md) · [Choose an experiment](docs/EXPERIMENTS.md) · [Open an issue](https://github.com/stancsz/amp/issues/new/choose)

[Roadmap](docs/ROADMAP.md) · [Documentation](docs/README.md) · [Release notes](CHANGELOG.md) · [MIT](LICENSE) · [Third-party materials and branding](NOTICE.md)
