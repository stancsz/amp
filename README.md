<p align="center">
  <img src="assets/baby-astra.jpg" width="138" alt="amp and Luna modeling game assets in eight scenes">
</p>

<h1 align="center">amp</h1>

<p align="center"><strong>Luna + amp = Mini Astra</strong></p>

<p align="center">Luna builds the game. With amp, she can borrow Astra’s eyes, ears, and taste.</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-387457" alt="MIT"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/research-preview%201-6456a6" alt="Research Preview 1"></a>
</p>

<p align="center">
  <a href="skills/README.md">Install amp</a> · <a href="docs/reference/ATTACHMENTS.md">Review media</a> · <a href="docs/RESEARCH.md">Research</a>
</p>

<p align="center"><sub>WARLINK RANGE 07　 /　 Unreal Engine　 /　 In-game capture</sub></p>

## What can hide between 900 frames?

Follow the white plate as Luna’s camera enters lane 07. Then watch the left hand as the reload begins. How many frames could you cut before the movement felt wrong?

<p align="center">
  <img src="assets/range07/entry.gif" width="49%" alt="Entering lane 07">
  <img src="assets/range07/reload.gif" width="49%" alt="Beginning a reload">
</p>

<p align="center"><sub>Entering the booth　 /　 Starting a reload　 ·　 Silent Cinema excerpts　 ·　 <a href="NOTICE.md">Credits</a></sub></p>

Luna helped build and test Warlink Range 07. When the team reviewed a separate 15-second gameplay clip, Astra challenged the way Luna had checked it.

> Could a few good frames hide a gap in the footage?

Luna went back to the master. At **60 fps**, that meant checking **900 frames**. Luna reported matching the entire sequence to seconds **7–22** of the original. [Read the field notes](docs/research/2026-12-20-luna-guidance/README.md).

## What to show Astra

| What Luna needs | What Astra can help judge | How Luna checks |
|---|---|---|
| **Eyes** | A still shows `0 / 10 shots`. Which two frames bracket the first change? | Find the exact frame in the source video. |
| **Ears** | Suppose a plate seems to ring early. Pair a timestamped frame grid with up to 15 seconds of PCM WAV audio. | Compare the waveform with the first visible movement and replay the passage. |
| **Taste** | Which opener helps a new player find the target, the walk into the booth or the reload? | Show each cut to first-time players and see where they look. |

These are example reviews. The GIFs above are silent.

### One question at most

Luna starts with a local test. If a decision still matters, the [amp skill](skills/amp/SKILL.md) helps Luna select the evidence and frame one question. The Rust CLI validates the request offline. With permission, it sends the reviewed inputs once and records a receipt. The original video stays local. Luna makes the edit and tests the result.

## When does Astra help?

| Study · scoring unit | Luna alone | Luna with Astra | Direct Astra |
|---|---:|---:|---:|
| [Delayed hint](docs/research/2026-12-19-r56/README.md) · tasks passed | 37/40 | **38/40** | 37/40 |
| [Detailed work order](docs/research/2026-12-20-workflow/FINDINGS.md) · extra checks passed on one Rust task | 6/8 | **7/8** | 8/8 |
| [Luna designs the tests](docs/research/2026-12-20-ownership64/FINDINGS.md) · fixes passing both the upstream suite and a regression test that caught the bug | 3/8 | **4/8** | 1/8 |

**Who writes the test matters.** On identical patches, moving test design from Astra to Luna raised joint passes from 1/8 to 4/8. The tests were scored separately and did not guide repairs.

Compare within each row. These experiments used different workflows and attempt counts. In the first, Luna’s second retry also reached 38/40 after a retrospective syntax fix. The results don’t establish model parity.

## Try it offline

After [installation](skills/README.md), invoke `$amp` in Codex or `/amp` in Claude Code. To try the CLI without sending anything, run the commands below from the repository root.

**Research Preview 1** includes real archived experiments and an offline Rust CLI. The [published preview](https://github.com/stancsz/amp/releases/tag/v0.1.0-preview.1) uses synthetic answers only. Replays and the default build need no account.

Local validation is offline. Live answers require a separately enabled Codex build, explicit provider selection and an authorized subscription.

With current stable Rust and the vendored dependencies, try both profiles offline.

```sh
cargo build --locked --offline
cargo run --locked --offline -- decide "Choose" --options A,B,C --provider fake
cargo run --locked --offline -- run --request tests/fixtures/decide.json --profile compact-v1 --provider fake
```

Expect A, then C in JSON. That difference is deliberate so you can detect a profile that was silently ignored. [CLI contracts](docs/reference/CONTRACTS.md) · [Profiles](docs/reference/CONFIGURATION.md) · [Receipts](docs/reference/TELEMETRY.md)

## Replay 40 tasks in a minute

Download and extract the source or clone the repository. From its root, run this with Python 3.10+ and the standard library.

```sh
python -X utf8 docs/research/2026-12-19-r56/replay.py
```

The last line should read `Retrospective self plus syntax correction [2] 38`. The script checks saved observations and recomputes scores. It never runs submitted patches or calls a model.

## v0.2 — Reliable Execution (in development)

The [local Rust commands](docs/reference/EXECUTION.md) verify file identity and captured test results and run a prerequisite before broad QA. They work offline without Python or provider credentials. The [amp workflow](skills/README.md) uses these checks to verify delivery.

## Local CI

Run `python tests/local_ci.py` from the repository root on Windows or Linux.
It runs the offline checks in order and stops at the first failure.
On Linux, also run `python tests/local_ci.py --schemas` for the schema consumer.
This job installs jsonschema 4.25.1 in a temporary virtual environment using pip.
Neither command publishes or deploys anything.

## Bring one failure

We're looking for **ten fresh cases**. Describe a failure and a way to tell whether it was fixed. A hint that made things worse is especially useful. You can also audit a score or design a paired trial.

[Start with one hint](CONTRIBUTING.md) · [Choose an experiment](docs/research/EXPERIMENTS.md) · [Open an issue](https://github.com/stancsz/amp/issues/new/choose)

[Roadmap](docs/ROADMAP.md) · [Documentation](docs/README.md) · [Release notes](CHANGELOG.md) · [MIT](LICENSE) · [Third-party materials and branding](NOTICE.md)
