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

[Optional Codex setup](skills/README.md) offers Solo, Balanced, Economy and custom profiles. Preview with `python tools/install.py --setup preview`.

## Creative Ownership in Balanced mode

**Astra owns taste. Luna handles the heavy lifting.** In Balanced mode the lead decides what the work should make someone feel. Luna takes on repetitive, token-intensive work such as sorting sources, preparing assets, rendering variants, encoding media, processing logs and running regression tests.

Astra looks at the finished image, listens to the mix and watches the cut with sound. For a game, Astra plays the loop and asks whether the next choice is interesting enough to keep playing. A smooth frame rate can confirm performance. Only playing can reveal how the controls feel. If Astra cannot see, hear or play the relevant result, that part stays unverified.

Astra writes the first word and the last. That includes the label on a button, a product launch story, a README, a GitHub Pages headline, and the instructions in AGENTS.md and SKILL.md. Astra also designs and writes every prompt, from a system instruction embedded in code to a brief for an image, video, animation, piece of music or sound effect.

For a launch video, Astra writes the script, plans the shots and writes the visual and music prompts. Luna checks facts, runs the authorized renders, builds the page and tests playback. If a line falls flat, Luna flags it and Astra rewrites it. Asking Astra to sign off on a Luna draft would skip the authorship this profile requires.

**The prompt handoff** starts with Astra supplying the exact prompt, a version and success criteria. Luna runs that version unchanged, checks the output and returns the original artifact, settings and test evidence. If the result misses the mark, Luna identifies the defect. Astra rewrites the prompt, Luna reruns it and Astra personally reviews the new result before delivery.

Preview the rules with `python tools/install.py --setup preview --mode balanced`. The installer leaves recognized equivalents in place and flags conflicts for review. These instructions guide the agents. They do not lock the editor or authorize publication.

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

### Choose an advisor

Use **routine** for everyday questions (Codex Sol 6.2 medium) and **strong** for consequential decisions (Codex Astra 6.3 medium). Build both Codex and external support with `cargo build --release --locked --offline --features codex,openrouter`. Inspect either tier offline.

```sh
amp config resolve --tier routine
amp config resolve --tier strong
```

Set variables in your process or home `~/.env`. See the [two-tier template](profiles/tiers.env.example). Empty values use defaults. Process values override file entries. Amp ignores project dotenv files. To route routine text questions to MiniMax M4 through OpenRouter, set these entries and supply `OPENROUTER_API_KEY` in the process.

```dotenv
AMP_ROUTINE_PROVIDER=openrouter
AMP_ROUTINE_MODEL=minimax/minimax-m4
AMP_ROUTINE_EFFORT=medium
AMP_ROUTINE_API_KEY=${OPENROUTER_API_KEY}
```

For another OpenAI-compatible service, set the provider to `openai-compatible`, specify `AMP_ROUTINE_BASE_URL` ending in the API version (for example `https://api.example.com/v1`), and use a dedicated key and exact model ID. Replace `ROUTINE` with `STRONG` to configure the other tier independently. The generic adapter appends `/chat/completions`, sends `reasoning_effort`, and requires HTTPS except on localhost or 127.0.0.1. The OpenRouter adapter uses its fixed URL and nested reasoning settings. Only the OpenRouter adapter expands the literal key reference above. Keep keys out of source control.

Use `--provider advisor --tier routine` for the selected route. Pass the same tier and resolved model to validation and dispatch. The consultation helper defaults to routine and accepts `--tier strong`. External requests are text only and billed by the selected service. Missing required settings stop dispatch. There is no automatic retry or escalation. Astra-specific release checks still require Astra.

Both tiers can use OpenRouter. Set `OPENROUTER_API_KEY` in your environment or home `~/.env` and use the literal reference below in `~/.env`. Never commit credentials. Choose model IDs and effort levels supported by the provider.

```dotenv
AMP_ROUTINE_PROVIDER=openrouter
AMP_ROUTINE_MODEL=minimax/minimax-m4
AMP_ROUTINE_EFFORT=medium
AMP_ROUTINE_API_KEY=${OPENROUTER_API_KEY}
AMP_STRONG_PROVIDER=openrouter
AMP_STRONG_MODEL=minimax/minimax-m4
AMP_STRONG_EFFORT=high
AMP_STRONG_API_KEY=${OPENROUTER_API_KEY}
```

Build with `cargo build --release --locked --features codex,openrouter,openai-api` to include all three adapters. Run `python tools/install.py --upgrade` to upgrade an existing installation. For optional automatic consultations see [stall detection](skills/README.md#codex-stall-detection). External consultations may incur charges.

For a direct OpenAI API request, select `--provider openai-api` with an explicit `--model` and set `OPENAI_API_KEY` in the process environment. This adapter uses the fixed Responses endpoint and separate API billing. It does not use the Codex subscription or either tier key. See [provider details](docs/reference/PROVIDERS.md).

Local validation is offline. Live answers require an enabled provider and its credentials.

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
