<h1 align="center">amp</h1>

![amp · CLI + agent skill — Show the work. Then ask.](assets/amp-banner.svg)

**Give your coding agent a second opinion on the one thing it can’t verify alone.**

A test passes. Would it have caught the original bug? With **amp**, your agent can take the failing case, the patch and that single question to another model. The agent stays on the task, runs the suggested check and records what happened.

[**Try it offline**](https://github.com/stancsz/amp#try-it-offline) · [Install for Codex or Claude Code](skills/README.md) · [Project site](https://stancsz.github.io/amp/) · [Research](docs/RESEARCH.md) · [简体中文](README.zh-CN.md)

## Creative Ownership in Balanced mode

**Astra owns taste. Luna handles the heavy lifting.** In Balanced mode the lead decides what the work should make someone feel. Luna takes on repetitive, token-intensive work such as sorting sources, preparing assets, rendering variants, encoding media, processing logs and running regression tests.

Astra looks at the finished image, listens to the mix and watches the cut with sound. For a game, Astra plays the loop and asks whether the next choice is interesting enough to keep playing. A smooth frame rate can confirm performance. Only playing can reveal how the controls feel. If Astra cannot see, hear or play the relevant result, that part stays unverified.

Astra writes the first word and the last. That includes the label on a button, a product launch story, a README, a GitHub Pages headline, and the instructions in AGENTS.md and SKILL.md. Astra also designs and writes every prompt, from a system instruction embedded in code to a brief for an image, video, animation, piece of music or sound effect.

For a launch video, Astra writes the script, plans the shots and writes the visual and music prompts. Luna checks facts, runs the authorized renders, builds the page and tests playback. If a line falls flat, Luna flags it and Astra rewrites it. Asking Astra to sign off on a Luna draft would skip the authorship this profile requires.

**The prompt handoff** starts with Astra supplying the exact prompt, a version and success criteria. Luna runs that version unchanged, checks the output and returns the original artifact, settings and test evidence. If the result misses the mark, Luna identifies the defect. Astra rewrites the prompt, Luna reruns it and Astra personally reviews the new result before delivery.

Preview the rules with `python tools/install.py --setup preview --mode balanced`. The installer leaves recognized equivalents in place and flags conflicts for review. These instructions guide the agents. They do not lock the editor or authorize publication.

## What can hide between 900 frames?

<p align="center">
  <img src="assets/range07/entry.gif" width="49%" alt="Walking into lane 07 toward the white target">
  <img src="assets/range07/reload.gif" width="49%" alt="The first movement of a reload">
</p>
<p align="center"><sub>Gameplay study · Silent gameplay excerpts · <a href="NOTICE.md">Credits</a></sub></p>

Watch the left hand begin to reload. If a few frames went missing, would a handful of sharp screenshots give it away?

That was the problem with a separate 15-second capture. Astra, the reviewer, questioned the sampling method. Luna, the agent doing the work, went back to the master and reported a match across **all 900 frames**, from second 7 to second 22 at 60 fps. [Read the review notes](docs/research/2026-12-20-luna-guidance/README.md).

The useful part of that exchange was a better test. You can use the same approach with a diff, a [grid of frames or a short WAV clip](docs/reference/ATTACHMENTS.md). The original video stays local.

## AMP Swarm

Invoke `$amp-swarm` to coordinate agents around a project goal. Each project defaults to one active Swarm with one Orchestrator. A second concurrent Swarm requires explicit user approval for that run. The [Swarm playbook](skills/amp-swarm/SKILL.md) covers ownership, grants, handoffs, independent review and scheduled management. The standalone CLI keeps a local project journal and makes no host calls. Existing [AMP Watch](skills/amp/references/watch.md) heartbeats remain thread-only. Host provisioning and unattended operation require capability checks and explicit authorization.

The [AMP Swarm guide](skills/amp-swarm/SKILL.md) describes the project-local Rust journal, role coordination and launch and resume within the current grant.

## Try it offline

With stable Rust installed, run these commands from the checkout. Dependencies are vendored. No API key is needed.

~~~sh
cargo run --locked --offline -- decide "Choose" --options A,B,C --provider fake
cargo run --locked --offline -- run --request tests/fixtures/decide.json --profile compact-v1 --provider fake
~~~

Expect **A** first, then **C** in JSON. The fake provider deliberately changes its answer so you can tell whether the CLI picked up the profile.

## Set up your agent

For Codex, build the adapter and install the matching CLI and both skills with Python 3.11+.

~~~sh
cargo build --release --locked --offline --features codex
python tools/install.py
~~~

On each PC, run the installer from the checkout. It registers [six user hooks](skills/README.md#install) in `~/.codex/hooks.json` and enables hooks in `~/.codex/config.toml`. Restart Codex and review the six AMP commands for trust on that PC. Copying the skill folders alone skips hook setup.

Start a fresh session and invoke `$amp` in Codex or `/amp` in Claude Code after [setting up your host](skills/README.md). The skill helps the agent choose evidence. The Rust CLI checks the request locally. A live consultation needs permission, an enabled provider and credentials. [Inspect a receipt](docs/reference/TELEMETRY.md).

The [optional cost-efficient setup](skills/README.md) covers Astra compaction at 64k, Luna defaults, Watch on Luna and daily catalog refresh.

### Choose who does the work

With Python 3.11+, preview the optional Codex settings before applying them.

~~~sh
python tools/install.py --setup preview --mode balanced
~~~

In **Balanced**, Astra leads the work and personally writes creative copy, prompts and key documents. Luna can check sources, build the layout and test it. The [review procedure](skills/amp/review.md) ties the reviewer’s verdict to the exact sample and final files. **Solo** keeps execution with Astra. **Economy** puts Luna in charge. [Compare profiles or build your own](skills/README.md).

### Choose who answers

A routine question about a test fixture and a decision about a data migration can go to different advisors. Inspect both routes offline.

~~~sh
amp config resolve --tier routine
amp config resolve --tier strong
~~~

To route both advisor tiers through the fixed OpenAI API, build with `--features openai-api`, set `OPENAI_API_KEY` in the process environment, and configure `AMP_ROUTINE_PROVIDER=openai-api` with `AMP_ROUTINE_MODEL=gpt-6.2-sol` and `AMP_STRONG_PROVIDER=openai-api` with `AMP_STRONG_MODEL=gpt-6.3-astra`. For Luna routine work, set `AMP_ROUTINE_MODEL=gpt-6-luna` instead. Leave tier base URLs and API keys unset. Use `amp config resolve --tier routine` and `amp config resolve --tier strong` to check the local settings. These checks do not validate the key or contact the API.

Use the [tier template](profiles/tiers.env.example) to select providers and models. For all three adapters, build with `--features codex,openrouter,openai-api`. OpenRouter and the direct OpenAI API accept text here and may incur charges. Direct API billing is separate from Codex. [Provider setup](docs/reference/PROVIDERS.md) · [Configuration](docs/reference/CONFIGURATION.md)

## Where did a second opinion help?

| Study Â· scoring unit | Luna alone | Luna with Astra | Direct Astra |
|---|---:|---:|---:|
| [Delayed hint](docs/research/2026-12-19-r56/README.md) Â· tasks passed | 37/40 | **38/40** | 37/40 |
| [Detailed work order](docs/research/2026-12-20-workflow/FINDINGS.md) Â· extra checks passed on one Rust task | 6/8 | **7/8** | 8/8 |
| [Luna designs the tests](docs/research/2026-12-20-ownership64/FINDINGS.md) Â· fixes passing both the upstream suite and a regression test that caught the bug | 3/8 | **4/8** | 1/8 |

**Who writes the test matters.** On identical patches, moving test design from Astra to Luna raised joint passes from 1/8 to 4/8. The tests were scored separately and did not guide repairs.

Compare within each row. These experiments used different workflows and attempt counts. In the first, Lunaâ€™s second retry also reached 38/40 after a retrospective syntax fix. The results donâ€™t establish model parity.

## Replay 40 tasks in a minute

Download and extract the source or clone the repository. From its root, run this with Python 3.10+ and the standard library.

```sh
python -X utf8 docs/research/2026-12-19-r56/replay.py
```

The last line should read `Retrospective self plus syntax correction [2] 38`. The script checks saved observations and recomputes scores. It never runs submitted patches or calls a model.

## v0.2 â€” Reliable Execution (in development)

The [local Rust commands](docs/reference/EXECUTION.md) verify file identity and captured test results and run a prerequisite before broad QA. They work offline without Python or provider credentials. The [amp workflow](skills/README.md) uses these checks to verify delivery.

## Product Quality Gate

Use the [decision checkpoints](skills/amp/references/checkpoints.md) to check decomposition, delegated taste, commitment, recovery and uncertain acceptance before consequential actions. The local gates record evidence and share the existing consultation allowance.

A passing technical check is not necessarily a good final product. The existing local hook can surface evidence-triggered review candidates when an actual product sample first appears, matched iterations stagnate, the direct experience is still unknown after tests, or a planned operation crosses an explicit time boundary. Use the [PQG producer interface](skills/amp/references/product-quality.md) to record a checkpoint. No model calls are automatic from PQG; unresolved judgments use the existing authorized consultation path and shared budget.

## Local CI

Run `python tests/local_ci.py` from the repository root on Windows or Linux.
It runs the offline checks in order and stops at the first failure.
On Linux, also run `python tests/local_ci.py --schemas` for the schema consumer.
This job installs jsonschema 4.25.1 in a temporary virtual environment using pip.
Neither command publishes or deploys anything.

## Bring one failure

We're looking for **ten fresh cases**. Describe a failure and a way to tell whether it was fixed. A hint that made things worse is especially useful. You can also audit a score or design a paired trial.

[Start with one hint](CONTRIBUTING.md) · [Choose an experiment](docs/RESEARCH.md) · [Open an issue](https://github.com/stancsz/amp/issues/new/choose)

[Roadmap](docs/ROADMAP.md) Â· [Documentation](docs/README.md) Â· [Release notes](CHANGELOG.md) Â· [MIT](LICENSE) Â· [Third-party materials and branding](NOTICE.md)
