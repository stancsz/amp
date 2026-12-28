<p align="center">
  <img src="assets/baby-astra.jpg" width="138" alt="amp and Luna modeling game assets in eight scenes">
</p>

<h1 align="center">amp</h1>

<p align="center"><strong>Luna + amp = Mini Astra</strong></p>

<p align="center">Luna builds the game. With amp, she can borrow Astraâ€™s eyes, ears, and taste.</p>

<p align="center">
  <a href="README.md">English</a> Â· <a href="README.zh-CN.md">ç®€ä½“ä¸­æ–‡</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-387457" alt="MIT"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/research-preview%201-6456a6" alt="Research Preview 1"></a>
</p>

<p align="center">
  <a href="skills/README.md">Install amp</a> Â· <a href="docs/reference/ATTACHMENTS.md">Review media</a> Â· <a href="docs/RESEARCH.md">Research</a>
</p>

<p align="center"><sub>WARLINK RANGE 07ã€€ /ã€€ Unreal Engineã€€ /ã€€ In-game capture</sub></p>

## What can hide between 900 frames?

Follow the white plate as Lunaâ€™s camera enters lane 07. Then watch the left hand as the reload begins. How many frames could you cut before the movement felt wrong?

<p align="center">
  <img src="assets/range07/entry.gif" width="49%" alt="Entering lane 07">
  <img src="assets/range07/reload.gif" width="49%" alt="Beginning a reload">
</p>

<p align="center"><sub>Entering the boothã€€ /ã€€ Starting a reloadã€€ Â·ã€€ Silent Cinema excerptsã€€ Â·ã€€ <a href="NOTICE.md">Credits</a></sub></p>

Luna helped build and test Warlink Range 07. When the team reviewed a separate 15-second gameplay clip, Astra challenged the way Luna had checked it.

> Could a few good frames hide a gap in the footage?

Luna went back to the master. At **60 fps**, that meant checking **900 frames**. Luna reported matching the entire sequence to seconds **7â€“22** of the original. [Read the field notes](docs/research/2026-12-20-luna-guidance/README.md).

## What to show Astra

| What Luna needs | What Astra can help judge | How Luna checks |
|---|---|---|
| **Eyes** | A still shows `0 / 10 shots`. Which two frames bracket the first change? | Find the exact frame in the source video. |
| **Ears** | Suppose a plate seems to ring early. Pair a timestamped frame grid with up to 15 seconds of PCM WAV audio. | Compare the waveform with the first visible movement and replay the passage. |
| **Taste** | Which opener helps a new player find the target, the walk into the booth or the reload? | Show each cut to first-time players and see where they look. |

These are example reviews. The GIFs above are silent.

## AMP Swarm

Invoke `$amp swarm` to coordinate agents around a project goal. The [Swarm playbook](skills/amp/references/swarm.md) covers ownership, grants, handoffs, independent review and scheduled management. The standalone CLI keeps a local project journal and makes no host calls. The Swarm monitor uses a self-contained thread-only heartbeat. Host provisioning and unattended operation require capability checks and explicit authorization.

## How amp works

The Amp skill can use [project recovery lessons](skills/amp/references/lessons.md) with a local Evo build that supports `evo lesson`. The Rust CLI remains standalone. At the first failure the skill can ask for a diagnostic under matching conditions. Only the projectâ€™s own verified observations count. Normal recovery stays available without Evo.

For a local comparison, build Evo in its checkout, then run `python -B tests/recovery_learning.py ../evo/target/debug/evo` from this checkout (append `.exe` on Windows). The suite uses temporary project homes, no providers and a scripted decision replay. It prints per-case results with and without lookup. Run `python -B tests/recovery_benchmark.py` for the baseline alone.

Luna starts with a local test. If the result leaves a question open, the [amp skill](skills/amp/SKILL.md) helps her choose what to show Astra. For a video review, she can share a grid of timestamped frames and keep the original clip on her machine.

With permission, Luna runs `amp` with the selected evidence. The CLI checks the request locally and makes **at most one provider call**.

```mermaid
sequenceDiagram
    participant L as Luna
    participant A as amp CLI
    participant P as Provider
    L->>A: Run one request with selected evidence
    A->>A: Check inputs, profile and provider capabilities
    alt A check fails
        A-->>L: Rejection and receipt (0 calls)
    else All checks pass
        A->>P: Send one request
        P-->>A: Answer or status
        A->>A: Validate the answer or classify the outcome
        A-->>L: Result and receipt (1 call)
    end
```

Luna checks Astraâ€™s advice against the original footage, makes the edit and tests it. [Read the architecture guide](docs/reference/ARCHITECTURE.md) for details on validation, provider limits and failure handling.

## When does Astra help?

| Study Â· scoring unit | Luna alone | Luna with Astra | Direct Astra |
|---|---:|---:|---:|
| [Delayed hint](docs/research/2026-12-19-r56/README.md) Â· tasks passed | 37/40 | **38/40** | 37/40 |
| [Detailed work order](docs/research/2026-12-20-workflow/FINDINGS.md) Â· extra checks passed on one Rust task | 6/8 | **7/8** | 8/8 |
| [Luna designs the tests](docs/research/2026-12-20-ownership64/FINDINGS.md) Â· fixes passing both the upstream suite and a regression test that caught the bug | 3/8 | **4/8** | 1/8 |

**Who writes the test matters.** On identical patches, moving test design from Astra to Luna raised joint passes from 1/8 to 4/8. The tests were scored separately and did not guide repairs.

Compare within each row. These experiments used different workflows and attempt counts. In the first, Lunaâ€™s second retry also reached 38/40 after a retrospective syntax fix. The results donâ€™t establish model parity.

## Try it offline

The [installation guide](skills/README.md) includes an optional cost-efficient setup for Astra compaction, Luna monitoring and daily catalog refresh. After installation, invoke `$amp` in Codex or `/amp` in Claude Code. To try the CLI without sending anything, run the commands below from the repository root.

**Research Preview 1** includes real archived experiments and an offline Rust CLI. The [published preview](https://github.com/stancsz/amp/releases/tag/v0.1.0-preview.1) uses synthetic answers only. Replays and the default build need no account.

### Choose an advisor

Use **routine** for everyday questions (Codex Sol 6.2 medium) and **strong** for consequential decisions (Codex Astra 6.3 medium). Build both Codex and external support with `cargo build --release --locked --offline --features codex,openrouter`. Inspect either tier offline.

```sh
amp config resolve --tier routine
amp config resolve --tier strong
```

For a Sol or Astra question, follow the [example request](skills/amp/SKILL.md). Give the objective, proposed approach and unresolved question on separate labeled lines. Include observed evidence and binding constraints. A local insufficient_context rejection spends no quota. A provider response of INSUFFICIENT counts as a dispatch. Keep its receipt and gather better evidence before reconsidering the decision. Receipt counts describe how much context was supplied. They cannot establish relevance or accuracy.

Set variables in your process or home `~/.env`. See the [two-tier template](profiles/tiers.env.example). Empty values use defaults. Process values override file entries. Amp ignores project dotenv files. To route routine text questions to MiniMax M4 through OpenRouter, set these entries and supply `OPENROUTER_API_KEY` in the process.

```dotenv
AMP_ROUTINE_PROVIDER=openrouter
AMP_ROUTINE_MODEL=minimax/minimax-m4
AMP_ROUTINE_EFFORT=medium
AMP_ROUTINE_API_KEY=${OPENROUTER_API_KEY}
```

For another OpenAI-compatible service, set the provider to `openai-compatible`, specify `AMP_ROUTINE_BASE_URL` ending in the API version (for example `https://api.example.com/v1`), and use a dedicated key and exact model ID. Replace `ROUTINE` with `STRONG` to configure the other tier independently. The generic adapter appends `/chat/completions`, sends `reasoning_effort`, and requires HTTPS except on localhost or 127.0.0.1. The OpenRouter adapter uses its fixed URL and nested reasoning settings. Only the OpenRouter adapter expands the literal key reference above. Keep keys out of source control.

Use `--provider advisor --tier routine` for the selected route. Pass the same tier and resolved model to validation and dispatch. The consultation helper defaults to routine and accepts `--tier strong`. External requests are text only and billed by the selected service. Missing required settings stop dispatch. There is no automatic retry or escalation. Astra-specific release checks still require Astra.

Local validation is offline. Live answers require an explicitly selected provider. The `codex` feature uses an authorized ChatGPT subscription; the separate `openai-api` feature uses `OPENAI_API_KEY` and is billed through the API account. The API route does not read Codex credentials or accept custom endpoints. Neither live provider runs in CI.

With current stable Rust and the vendored dependencies, try both profiles offline.

```sh
cargo build --locked --offline
cargo run --locked --offline -- decide "Choose" --options A,B,C --provider fake
cargo run --locked --offline -- run --request tests/fixtures/decide.json --profile compact-v1 --provider fake
```

Expect A, then C in JSON. That difference is deliberate so you can detect a profile that was silently ignored. [CLI contracts](docs/reference/CONTRACTS.md) Â· [Profiles](docs/reference/CONFIGURATION.md) Â· [Receipts](docs/reference/TELEMETRY.md)

## Replay 40 tasks in a minute

Download and extract the source or clone the repository. From its root, run this with Python 3.10+ and the standard library.

```sh
python -X utf8 docs/research/2026-12-19-r56/replay.py
```

The last line should read `Retrospective self plus syntax correction [2] 38`. The script checks saved observations and recomputes scores. It never runs submitted patches or calls a model.

## v0.2 â€” Reliable Execution (in development)

The [local Rust commands](docs/reference/EXECUTION.md) verify file identity and captured test results and run a prerequisite before broad QA. They work offline without Python or provider credentials. The [amp workflow](skills/README.md) uses these checks to verify delivery.

## Local CI

Run `python tests/local_ci.py --fast` for quick deterministic feedback while editing. This subset does not replace the full run below.

Run `python tests/local_ci.py` from the repository root on Windows or Linux.
It runs the offline checks in order and stops at the first failure.
On Linux, also run `python tests/local_ci.py --schemas` for the schema consumer.
This job installs jsonschema 4.25.1 in a temporary virtual environment using pip.
Neither command publishes or deploys anything.

## Bring one failure

We're looking for **ten fresh cases**. Describe a failure and a way to tell whether it was fixed. A hint that made things worse is especially useful. You can also audit a score or design a paired trial.

[Start with one hint](CONTRIBUTING.md) Â· [Choose an experiment](docs/research/EXPERIMENTS.md) Â· [Open an issue](https://github.com/stancsz/amp/issues/new/choose)

[Roadmap](docs/ROADMAP.md) Â· [Documentation](docs/README.md) Â· [Release notes](CHANGELOG.md) Â· [MIT](LICENSE) Â· [Third-party materials and branding](NOTICE.md)
