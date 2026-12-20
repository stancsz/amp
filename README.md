<p align="center">
  <img src="assets/baby-astra.jpg" width="190" alt="amp — a star holding a sleeping moon">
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

<p align="center"><strong>Luna + amp = Mini Astra</strong></p>

Luna builds the game. Astra gets one question. **amp** helps Luna decide what to show, what to ask, and how to test the answer.

![Warlink Range 07 in Unreal Engine, with a gloved hand tilting the rifle above the bench and sunlit targets beyond](assets/range07/reload.jpg)

*Warlink Range 07 · Unreal Engine · In-game screenshot*

[Install amp](skills/README.md) · <a href="#try-it-offline">Try it offline</a> · [Read the research](docs/RESEARCH.md)

## Fifteen seconds on the range

Watch the white plate as you walk into lane 07. Then watch the left hand as the rifle turns. A screenshot can sell either moment. The hard part is everything in between.

<p align="center">
  <img src="assets/range07/entry.gif" width="49%" alt="Walking from the booth entrance to the firing line in lane 07">
  <img src="assets/range07/reload.gif" width="49%" alt="Turning back from the range controls and beginning a reload">
</p>

*Two silent excerpts from the Cinema capture. [Media credits](NOTICE.md)*

Luna helped build and test Warlink Range 07 alongside other contributors. During review of a separate 15-second gameplay cut, Astra raised a question through amp. **How do you know the clip didn’t skip a beat between the frames you sampled?**

Luna went back to the master. At 60 frames per second, the cut had 900 frames. Luna reported matching all 900, in order, to seconds 7–22 of the original. A handful of perfect screenshots could have hidden a missing interval.

That’s the idea behind Mini Astra. A smaller agent does the work and borrows a frontier model’s judgment at the point where it matters. The [Warlink field notes](docs/research/2026-12-20-luna-guidance/README.md) document that exchange. They don’t establish that Luna and Astra perform equally.

## How Luna borrows Astra’s eyes, ears, and taste

![The view from lane 07 with a paper target at ten metres, two steel plates and a shot counter on the right](assets/range07/lane.jpg)

**Eyes.** Look at the counter on the right. One full-resolution image is enough to read `0 / 10 shots`. To ask when the counter changes, Luna can send a numbered grid of frames with timestamps. Astra can point to the moment worth checking. Luna opens the original footage to verify it.

**Ears.** Imagine a plate rings before it moves. Luna can pair the frames with up to 15 seconds of PCM WAV audio and give both the same starting time. Astra can flag a suspected mismatch. Luna checks the waveform against the first frame of movement and plays the passage again. This is an example review you can run with [attachments](docs/ATTACHMENTS.md).

**Taste.** Which shot belongs in the trailer? The reload shows off the animation. For a first-time player, the walk into the booth reveals where to stand, where to look, and what to try. Give Astra the audience and a single contact sheet comparing both cuts, and ask what each one leaves unclear. Luna can test the choice by watching a new player take the first turn.

## What amp does

1. **Luna checks locally first.** The [skill](skills/amp/SKILL.md) helps the agent isolate one decision that could change the result. If a local test settles it, the task costs zero Astra calls.
2. **amp carries one question.** Luna selects the evidence and validates the request offline. With permission, the standalone Rust CLI sends the reviewed inputs once and records a receipt. The original video stays local. There’s no automatic retry.
3. **Luna tests the advice.** A suggestion becomes a check against the working build, the source footage, or the user’s actual experience. Luna owns the edit and the result.

## Try it offline

**Research Preview 1** includes real archived experiments and an offline Rust CLI. The [published preview](https://github.com/stancsz/amp/releases/tag/v0.1.0-preview.1) uses synthetic answers only. Replays and the default build need no account.

Local validation is offline. Live answers require a separately enabled Codex build, explicit provider selection and an authorized subscription.

With current stable Rust and the vendored dependencies, try both profiles offline.

```sh
cargo build --locked --offline
cargo run --locked --offline -- decide "Choose" --options A,B,C --provider fake
cargo run --locked --offline -- run --request tests/fixtures/decide.json --profile compact-v1 --provider fake
```

Expect A, then C in JSON. That difference is deliberate so you can detect a profile that was silently ignored. [CLI contracts](docs/CONTRACTS.md) · [Profiles](docs/CONFIGURATION.md) · [Receipts](docs/TELEMETRY.md)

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

## Bring one failure

We're looking for **ten fresh cases**. Describe a failure and a way to tell whether it was fixed. A hint that made things worse is especially useful. You can also audit a score or design a paired trial.

[Start with one hint](CONTRIBUTING.md) · [Choose an experiment](docs/EXPERIMENTS.md) · [Open an issue](https://github.com/stancsz/amp/issues/new/choose)

[Roadmap](docs/ROADMAP.md) · [Documentation](docs/README.md) · [Release notes](CHANGELOG.md) · [MIT](LICENSE) · [Third-party materials and branding](NOTICE.md)
