# amp

Invoke `$amp` for individual work or `$amp-swarm` for coordination in Codex. Use `/amp` and `/amp-swarm` in Claude Code. Read Recovery and relevant guides unless local instructions require all. Use the [stuck check](amp/SKILL.md#when-luna-gets-stuck) after failed predictions. The check runs only when invoked and sends nothing without an authorized slot. Run `python -I -B tests/starters.py` with AMP_BIN set for the offline reload regression. Both skills ship in the same installation. The standalone `amp` CLI handles a single validated consultation when needed. Installing the skill grants no permission to send data.

## Install

Build the CLI and install the [amp](amp/SKILL.md) and [amp-swarm](amp-swarm/SKILL.md) bundles together from the repository root. Use Python 3.11+ for the default Codex hook setup and a matching Rust toolchain. Include the optional Codex adapter only when needed.

```sh
cargo build --release --locked --offline --features live,openrouter
python tools/install.py
```

After restarting Codex, check the hook list on each machine. Expect one of each label below, with commands pointing to that machine’s `~/.agents/skills/amp/scripts/` directory. Review trust locally. Never copy another PC’s hook paths or trust settings.

| Hook labels | Script |
| --- | --- |
| `AMP SessionStart`, `AMP UserPromptSubmit`, `AMP SubagentStart`, `AMP PreToolUse` | `thread_guard.py` |
| `AMP PostToolUse` | `auto_amp.py --mode detect` by default |
| `AMP Stop` | `range_stop.py` (requires an [approved scope](../docs/range-stop.md) to continue) |

For an existing pair, inspect the installation and use `python tools/install.py --upgrade`. The installer backs up the CLI and both skills outside discovery. Restore with `python tools/install.py --restore BACKUP_DIRECTORY`. Verify `amp guard --help` and `amp task --help`, then start a fresh session and confirm two entries named amp and amp-swarm. For other hosts copy the complete bundle to the host's skill directory and keep the matching CLI on PATH.

## Optional cost-efficient setup

Use this when Luna can handle routine work at lower cost. Keep Astra for decisions and final checks. The [setup script](../tools/cost_setup.py) sets automatic compaction to 64,000 tokens for Astra only. It preserves context windows, Luna defaults and your usual model. Savings depend on your workload and pricing.

From the repository root with Python 3.11+ and Codex on PATH, preview and then apply.

```sh
python tools/cost_setup.py
python tools/cost_setup.py --apply
```

If a global compaction threshold blocks setup, review it before running `python tools/cost_setup.py --apply --remove-global-limit`. This returns other models to their catalog defaults. Keep the printed backup path. Restart Codex and check `codex debug models` for `auto_compact_token_limit` on Astra and unchanged Luna entries.

**Refresh automatically.** The script rebuilds the catalog from Codex’s local `models_cache.json`. On Windows, preview and enable the daily task in PowerShell from a trusted checkout that will stay in place.

```powershell
./tools/cost_refresh.ps1
./tools/cost_refresh.ps1 -Enable
```

This refreshes immediately and schedules a daily run at 09:00 local time while signed in. On other hosts, schedule `python /absolute/path/to/tools/cost_setup.py --refresh` daily with the same Codex home and Codex on PATH.

Refresh reads the latest models Codex has cached. A missing cache or one older than seven days leaves the previous catalog in place. Check your Codex sign-in, let Codex update its cache and retry `python tools/cost_setup.py --refresh`. Restart Codex to load a changed catalog.

**Run Watch on Luna.** Select `gpt-6-luna` in the coordinator before [setting up Watch](amp/references/watch.md). For an authorized existing monitor, switch its coordinator in place. Check the next completed scheduled turn for the Luna model and the expected thread reads. Leave refresh outside the heartbeat.

**Undo.** Run `./tools/cost_refresh.ps1 -Disable` or remove your scheduled refresh. Restore the previous catalog and compaction settings from the backup, keeping later edits. Restart Codex.

For lightweight delegation, review the [short global AGENTS.md reference](../setup/AGENTS.md) and merge the parts you want into your existing instructions.

## Set up a project

The Codex installer copies the CLI and both skills and enables six AMP hooks by default. Global instructions require separate setup. Use `--no-hook` to preserve existing hook settings.

### Optional cost-efficient setup

Use this when Luna can handle routine work at lower cost. Keep Astra for decisions and final checks. The [setup script](../tools/cost_setup.py) sets automatic compaction to 64,000 tokens for Astra only. It preserves context windows, Luna defaults and your usual model. Savings depend on your workload and pricing.

From the repository root with Python 3.11+ and Codex on PATH, preview and then apply.

```sh
python tools/cost_setup.py
python tools/cost_setup.py --apply
```

If a global compaction threshold blocks setup, review it before running `python tools/cost_setup.py --apply --remove-global-limit`. This returns other models to their catalog defaults. Keep the printed backup path. Restart Codex and check `codex debug models` for `auto_compact_token_limit` on Astra and unchanged Luna entries.

**Refresh automatically.** The script rebuilds the catalog from Codex’s local `models_cache.json`. On Windows, preview and enable the daily task in PowerShell from a trusted checkout that will stay in place.

```powershell
./tools/cost_refresh.ps1
./tools/cost_refresh.ps1 -Enable
```

This refreshes immediately and schedules a daily run at 09:00 local time while signed in. On other hosts, schedule `python /absolute/path/to/tools/cost_setup.py --refresh` daily with the same Codex home and Codex on PATH.

Refresh reads the latest models Codex has cached. A missing cache or one older than seven days leaves the previous catalog in place. Check your Codex sign-in, let Codex update its cache and retry `python tools/cost_setup.py --refresh`. Restart Codex to load a changed catalog.

**Undo.** Run `./tools/cost_refresh.ps1 -Disable` or remove your scheduled refresh. Restore the previous catalog and compaction settings from the backup, keeping later edits. Restart Codex.

### Optional global setup

Start with the [short global AGENTS.md reference](../setup/AGENTS.md). Keep repository commands local. The [Astra/Luna profile](../setup/luna-execution.md) is optional. Apply worker rules only to workers. If a mandatory rule requires file access or delegation during a scheduled check, resolve it before enabling the monitor.

1. With permission, back up `~/.codex/AGENTS.md` if it exists. Merge [Project notes](../AGENTS.md#project-notes) for continuity outside AMP sessions. For Astra/Luna delegation, also merge [Recommended delegation workflow](../AGENTS.md#recommended-delegation-workflow). Preserve personal settings, model choices and approval limits.
2. On upgrade, compare the existing sections with the current recommendations. Merge changes once, remove duplicate rules and review the diff. Keep project-specific instructions in the project.
3. Start a new session. Check that a simple question gets a direct answer and a reversible task has a clear handoff and acceptance check. Verify that the first substantive task creates private project notes and that resuming reuses the task ID.
4. To undo the instructions, restore the saved sections or remove only the additions. Preserve later edits. The installer restore command covers the CLI and skill separately.

From the target project root, use PowerShell or a POSIX shell. Choose a fresh lowercase task ID using letters, digits, hyphens or underscores.

```sh
python "$HOME/.agents/skills/amp/scripts/workspace.py" 2026-12-20-export-check
```

The helper prints two private paths under `.amp/private-notes/<project-id>/` by default and ignores the store in Git. Set `AMP_NOTES_DIR` to override the base, relative to the project root or absolute. To resume legacy global notes, explicitly select their original base. Existing notes remain untouched. The resolved project root determines the ID. Run the same command again to resume. Existing edits survive. A new task ID shares project memory and starts a fresh scratch file.

For a long export task, try one file before running the batch. If the CSV opens but the PDF loses a page, keep the CSV evidence and isolate the failing page. After an interruption, the scratch list might read

```md
## Outcomes
- [x] CSV round trip | v1 reopened with 12 rows
- [ ] PDF preserves all four pages
```

Append `--remaining` to the command above to see the open PDF check (exit 1). Keep other notes under separate level-two headings. Missing or malformed lists and checked rows without a nonempty evidence note after `|` return 2. Exit 0 means every listed row has a check and a note. The agent still needs to verify the evidence and reconcile the list with the request.

1. Read `MEMORY.md` and `tasks/<task-id>/SCRATCH.md`. Check past lessons against the current project.
2. Write the goal, checks and next action in scratch before editing. Track attempts, Astra suggestions and verification as you work.
3. At handoff, include the task ID and next action. At completion, record results and promote dated, verified lessons to memory.

The helper works offline. It leaves the [optional task journal](../docs/reference/CONTINUITY.md) separate. Keep secrets and raw conversations out of both files.

## How Luna uses Astra

Upgrade the skill and executable together. Verify that `amp validate --help`
includes `--review` and that `amp task --help` shows the resume example.
The skill pins an authorized Astra model, checks [reviewed inputs](../docs/reference/CONTRACTS.md)
and uses a fresh numbered marker per decision beside task scratch. An optional journal records
the reservation and attempt. Keep the marker through interruptions. With no
permission for model calls, do the verification locally.

Luna investigates locally and uses up to 20 consultations per task for distinct decisions or changed evidence. Only an explicit user request reserves a separate final review. For example, when several deployment steps depend on a disputed compatibility rule, resolve that rule before reviewing individual edits. When a test filter clearly selected zero tests, correct the filter locally. If advice fixes ranking but breaks dependency tracking, reopen the dependency result and retest locally. A resumed task inherits the original allowance.

For a delegated creative decision, the amp skill records Luna's initial choice, follows Astra's determinate choice, and checks the preserved structured Astra response and referenced artifact hashes with the packaged `scripts/taste_gate.py`. A trusted host must capture that response directly because its JSON hash is not a cryptographic signature. A reviewer still checks that the artifact implements the declared option. Luna's personal preference and audience preference cannot override Astra under the user's standing mandate; safety, factual, accessibility, infeasibility, or later explicit user-instruction exceptions need evidence and review.

## Try it

- `$amp A deleted test target still passes CI. Prove the target ran.`
- `$amp Review the proposed JSON default against these two existing scripts.`
- `$amp Check whether the tutorial cue matches this recording and explain how to test the fix.`

The [video guide](amp/references/video.md) lists optional local dependencies. See [attachment limits](../docs/reference/ATTACHMENTS.md) before preparing a request.

## 安装与使用

安装后，在目标项目根目录运行上面的 `workspace.py` 命令。新任务使用新的任务 ID，继续任务时沿用原 ID。脚本只创建缺失的文件。先读项目共享的 `MEMORY.md` 和当前任务的 `SCRATCH.md`，再把目标、验收条件和下一步写入后者。随工作进展记录尝试、Astra 建议和验证结果。完成时把可复用且已验证的经验连同日期和证据写入前者。可选的 amp 任务日志保持独立。安装程序不会修改全局 `AGENTS.md`。

将整个 `skills/amp` 目录复制到技能目录，重新启动会话，输入 `$amp` 即可。每次调用都会综合所有指南，只执行与任务相关的检查。升级前将旧版七个目录及其链接备份到技能目录之外。安装不代表授权发送数据。

## Codex stall detection

The Codex installer registers the [Amp hooks](amp/SKILL.md#automatic-stall-detection) by default and enables the hooks feature. The six events are SessionStart, UserPromptSubmit, SubagentStart, PreToolUse, PostToolUse and Stop. Hooks supply guidance and signals when Codex invokes them. Stop follows the [scoped follow-up rules](../docs/range-stop.md) and remains inactive without an approved private scope. Review trust in Codex after installation. Use `--no-hook` to leave hook settings unchanged. For an existing install, run

```sh
python -I -B "$HOME/.agents/skills/amp/scripts/install_hook.py" --mode detect
```

For selected project scope use `--mode selected --project-root PATH` and add `--project-cwd PATH` for each permitted nested directory. Use absolute paths to existing directories. Only explicit `--mode all` permits consultations across projects. The installer preserves other hooks and never grants trust. To change scope or uninstall, remove only Amp entries from the user hooks.json first. Check the effective hook list after restart. Run `python -I -B tests/auto_amp.py` for offline regression tests.


## Codex profiles

Run `python tools/install.py --setup guided` for a profile picker and a confirmation prompt. Press Enter at confirmation to keep current files.

Optional setup requires Python 3.11+. Run from the checkout after installing the matching bundle. Normal install, upgrade and restore leave these settings alone. Run preview again when upgrading.

```sh
python tools/install.py --setup status
python tools/install.py --setup preview --mode balanced
python tools/install.py --setup apply --mode balanced
python tools/install.py --setup rollback
```

| Profile | Instructions | Execution limit and end-of-turn trigger |
|---|---|---|
| balanced (default) | Astra owns taste and authorship, views renders, listens to audio and plays games firsthand. Up to two fresh Luna workers use AMP. | 160,000 and 50% |
| solo | Astra executes with project memory | Keep user values |
| economy | Luna leads and executes with AMP | 100,000 and 40% |
| custom | Exact selection via --modules | Supply --tokens or --percent for context |

Balanced includes `creative-ownership`. To preview only this module on a fresh setup, run `python tools/install.py --setup preview --mode custom --modules creative-ownership`. Include any previously managed modules you want to keep. Astra writes the first draft and all revisions. Luna handles repetitive, token-heavy execution and implements approved material unchanged. Astra judges creative intent, visual quality, music, audiovisual timing and gameplay. Missing first-hand access leaves the corresponding judgment open. A review-only rule cannot satisfy authorship. An explicit all-prompts rule covers image, video and music prompts. A single medium alone leaves the broader requirement open.

These are trial presets. Percentages govern when to compact. Context windows vary. Neither quality parity nor savings are guaranteed. Model selection, delegation, the optional goal clock and reporting are instructions to the host. They do not change subscriptions, force a model, schedule a daemon or authorize data transfer. A cached catalog entry does not establish account access.

```sh
python tools/install.py --setup preview --mode custom --modules project-memory,goal-audit
python tools/install.py --setup preview --mode custom --modules context --tokens 160000 --percent 50
python tools/install.py --setup preview --modules astra-review,creative-ownership,luna-execution,amp-usage,project-memory,goal-audit,context
python tools/install.py --setup uninstall
```

Review the managed diff before using apply with the same flags. A selection replaces all prior AMP-managed modules. User-owned TOML keys win. The installer compares individual rules with user-written instructions after separating any previous managed block. It uses local English and Chinese patterns, numeric limits and normalized sentence matches. No language model receives the file. Status and preview list rule IDs under `semantic_rules`. Covered rules stay user-owned. Only missing rules are proposed. Recognized conflicts go to review and are skipped. Fenced examples, comments and block quotes are ignored. Unfamiliar phrasing or scope may be misclassified, so check the diff. A managed block that you edited by hand still requires manual reconciliation. Uninstall removes only managed settings. Rollback reverses the latest setup change if affected files still match. Local .codex/setup-backups can contain private configuration. Protect it like the originals. For an isolated destination use --home PATH before --setup. The target is PATH/.codex.

Status shows cached windows and isolated CLI readback. Add --desktop PATH to probe a trusted desktop Codex runtime executable as well. Unsupported settings are skipped on first install. Offline --support both, tokens or none bypasses detection. Use only with independent evidence. Restart the client after changes. Readback does not prove compaction occurred.

See [review and usage checks](amp/review.md) for review tickets, regression cases and local metering. Start with a representative sample. Compare matched work and distinct advisor receipts before claiming savings.
