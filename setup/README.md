# Install or upgrade AMP

Use a current stable Rust toolchain with the native linker and Python 3.10 or newer for setup. Windows builds need the MSVC toolchain and C++ Build Tools with the Windows SDK (WinSQLite). Other platforms need the system SQLite 3 library and development linker files. Rust dependencies are vendored. Run from the repository root.

```sh
cargo build --release --locked --offline
python -B tools/install.py
amp --version
```

Ensure `~/.cargo/bin` is on your PATH. The installer places the binary there and installs `amp`, `continuous-improvement`, `design-principles`, `project-goals` and `empirical-research` under `~/.agents/skills/`. AMP reads `continuous-improvement` once per task by default and the other three companion skills on demand. [Local task telemetry](#task-telemetry) supports cross-session learning. Each skill can also be invoked directly. The installer probes the staged and installed binary offline. Everyday use needs no Python. Restart your host to refresh skill discovery. [Optional personal instructions](AGENTS.md) are provided for manual review.

## Existing installation

Close active AMP processes and pause host sessions using legacy hooks. Build as above, then replace the install command with the following.

```sh
python -B tools/install.py --upgrade
```

The one-time migration checks the previous skill and optional Swarm bundle against known files. It examines `~/.codex/hooks.json` for the six standard AMP registrations. Customized or ambiguous entries stop the upgrade for manual review. Preserve your changes before reconciling them with the old distribution. Personal instructions are never edited. Review warnings about instructions requiring legacy task logs, automatic consultation or multiple agents.

The installer saves the previous binary, skill bundles and any affected hook configuration together under `~/.amp-backups/amp-…`. It detaches recognized hooks before replacing scripts, preserves unrelated registrations and restores the original targets on failure. Keep the printed backup directory private. Repeating a successful upgrade with identical inputs leaves the installation unchanged. Old task logs, private notes and historical databases remain in place.

To undo the upgrade, stop active sessions and run the copy of `restore.py` in the printed backup directory. Substitute your actual path.

```sh
python -B /path/to/backup/restore.py
```

The backup includes the restore code and manifest. It checks for later edits before changing files and restores scripts before reattaching hooks. If it reports a conflict, preserve the changed files and reconcile them manually. For a disposable installation, pass `--home PATH` to the installer. Use `--binary PATH` to select a specific locally built binary.

## Configure optional advice

- Set `OPENAI_API_KEY` in the process environment for the API. AMP never imports keys from an environment file. Only an absent key selects Codex. That route requires an existing subscription login available in the local Codex credentials file.
- Review and remove legacy AMP routing overrides from the environment and `~/.env` before consulting. This includes `AMP_ROUTINE_*`, `AMP_STRONG_*`, `BABY_ASTRA_*`, provider or model pins and custom base URLs. AMP rejects conflicting settings to prevent an unintended billable request.
- Run `amp route` and follow the [review and authorization procedure](../skills/amp/SKILL.md#optional-astra-advice). Keep authorization scoped to the single approved invocation. Never store it in your shell profile.

Local work needs no provider configuration. New installs register no hooks or scheduled tasks.

## Try it offline

After installation, run this PowerShell example from the repository root. It uses a synthetic visual cue and does not need credentials.

```powershell
$cue = "docs/research/2026-12-19-initial-pilot/fixtures/visual/cue.png"
$review = amp validate --provider fake --review --request examples/media.json --attach $cue | ConvertFrom-Json
$review
$marker = Join-Path $HOME (".amp-" + [guid]::NewGuid() + ".once")
amp run --provider fake --request examples/media.json --attach $cue --review-sha256 $review.review_sha256 --once $marker
```

The receipt should show `synthetic: true` and `dispatch_count: 1`. Reusing the marker is rejected. Keep it separate from recovery notes.

## Task telemetry

Continuous Improvement checks project learnings before substantive work and records meaningful outcomes at completion. The agent chooses what to record. There is no background monitor or upload by the CLI. Use only non-sensitive summaries.

- **Telemetry** records a topic, outcome and UTC timestamp.
- **Evidence** describes the actual check or feedback supporting that outcome.
- **Learnings** are optional lessons the agent rechecks against current conditions. A newer result without a lesson suspends earlier advice for that topic.

Run these commands inside the project. Each list shows up to 20 recent records. Omit the topic for all topics.

~~~sh
echo '{"topic":"search","outcome":"success","evidence":"All 18 queries passed","learning":"Include archived notes in the search index."}' | amp telemetry record -
amp telemetry history search
amp learnings
amp telemetry forget 1
~~~

Use a lowercase topic with letters, digits and hyphens (1–64 characters). Outcomes are success, failure or inconclusive. Omit the learning for inconclusive results. Forget removes the specified project record and may expose the previous lesson again.

AMP stores plain text in `~/.amp/telemetry.sqlite3`, separate from older data. Project scope is a hash of the nearest Git root path or the current directory outside Git. Moving a checkout starts a new scope. Set `AMP_TELEMETRY_DIR` to an absolute private directory to relocate storage or `AMP_TELEMETRY=off` to disable reads and writes. Removing the database with AMP stopped clears all projects. These records do not change global skills or train a model.
