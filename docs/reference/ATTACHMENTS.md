# Local attachments and optional Codex consultations

This guide describes the development branch after Research Preview 1. The original tag is offline and text-only. The default build still needs no credentials.

## Validate before sending

From the repository root with stable Rust, use the two synthetic pilot fixtures below. Run the same command on one line in PowerShell.

```sh
cargo build --locked --offline
cargo run --locked --offline -- validate --request examples/media.json --attach docs/research/2026-12-19-initial-pilot/fixtures/visual/cue.png --attach docs/research/2026-12-19-initial-pilot/fixtures/audio/speech.wav
cargo run --locked --offline -- run --request examples/media.json --provider fake --attach docs/research/2026-12-19-initial-pilot/fixtures/visual/cue.png --attach docs/research/2026-12-19-initial-pilot/fixtures/audio/speech.wav
```

Validate reports the prepared dimensions, audio frame count and sample rate. The fake provider sees prepared data and returns a synthetic answer. Files are read locally in argument order from the current working directory. Paths belong on the command line only. The v1 JSON request cannot cause filesystem reads.

For skill consultations, review stable private copies, pass the same ordered files to [review and run](CONTRACTS.md) and check the fingerprint. Matching sizes and dimensions alone cannot establish identity. The CLI compares the loaded contents before sending and uses those same buffers for dispatch.

| Attachment | Preparation and hard limits |
|---|---|
| PNG, JPEG | Decode and apply orientation, scale long edge to at most 1280, re-encode as PNG without source metadata. Maximum source edge 4096 and 8 million pixels. Crop fine text locally first. |
| WAV | Decode and re-encode 16-bit integer PCM, mono or stereo, 8–48 kHz. At most 15 seconds combined. Aim for 8 seconds around a known event. |
| UTF-8 text and source | 64 KiB combined. Common text, Markdown, JSON, TOML, CSV, YAML, code and shell file extensions. No execution. |
| Video | Prepare one [N×N grid](../../skills/amp/references/video.md) locally. Attach that PNG and an optional separate WAV excerpt. No direct video transmission. |

At most four regular files, 8 MiB per input and 8 MiB combined after preparation. Direct symlinks, URLs, empty files, known credential filenames and unsupported formats fail before dispatch. This is not a secret scanner. Only select trusted local files. Review all content including screenshots and source code. Prepared attachments are extra evidence, separate from the soft text target.

## Optional live check

Use an authorized ChatGPT subscription with file-backed Codex sign-in. Run `codex login status` first. Build with a working C toolchain for TLS, such as MSVC Build Tools on Windows. Only the last command below makes a live request, which consumes subscription usage.

```sh
cargo build --locked --offline --features codex
cargo run --locked --offline --features codex -- run --provider codex --request examples/media.json --attach docs/research/2026-12-19-initial-pilot/fixtures/visual/cue.png --attach docs/research/2026-12-19-initial-pilot/fixtures/audio/speech.wav
```

Cargo's offline flag controls dependency resolution. Explicit --provider codex sends the request and selected evidence over the network. The expected content for these fixtures is 83242 and elephant. Check status, dispatch count, served model and usage. A timeout or partial answer is never retried. This experimental transport may change with the service. See [provider limitations](PROVIDERS.md).

## Development checks

Run `python tests/starters.py` after building. Run `python tests/grid.py` with NumPy and OpenCV installed to verify time windows, frame order and overwrite protection. Run `python tests/evaluation.py` to verify [paired scoring](../../experiments/README.md). None of these tests sends live requests.
