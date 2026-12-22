# amp

Invoke `$amp` in Codex or `/amp` in Claude Code. Read Recovery and relevant guides unless local instructions require all. Use the [stuck check](amp/SKILL.md#when-luna-gets-stuck) after failed predictions. The check runs only when invoked and sends nothing without an authorized slot. Run `python -I -B tests/starters.py` with AMP_BIN set for the offline reload regression. No specialist selection or separate installation is needed. The standalone `amp` CLI handles a single validated consultation when needed. Installing the skill grants no permission to send data.

## Install

Build the CLI and install the [amp bundle](amp/SKILL.md) together from the repository root. Use Python 3.10+ and a matching Rust toolchain. Include the optional Codex adapter only when needed.

```sh
cargo build --release --locked --offline --features codex
python tools/install.py
```

For an existing pair, inspect the installation and use `python tools/install.py --upgrade`. The installer backs up both components outside discovery. Restore with `python tools/install.py --restore BACKUP_DIRECTORY`. Verify `amp guard --help` and `amp task --help`, then start a fresh session and confirm one entry named amp. For other hosts copy the complete bundle to the host's skill directory and keep the matching CLI on PATH.

## Set up a project

Installation copies the CLI and skill. The agent creates notes on the first substantive task in each project. To enable the workflow outside amp sessions, have the setup agent merge the Project notes section of [AGENTS.md](../AGENTS.md) into `~/.codex/AGENTS.md` with permission. Preserve existing instructions and check for duplicates. No hooks are needed.

From the target project root, use PowerShell or a POSIX shell. Choose a fresh lowercase task ID using letters, digits, hyphens or underscores.

```sh
python "$HOME/.agents/skills/amp/scripts/workspace.py" 2026-12-20-export-check
```

The helper prints two private paths under `~/.codex/project-notes/<project-id>/`. The resolved project root determines the ID. Run the same command again to resume. Existing edits survive. A new task ID shares project memory and starts a fresh scratch file.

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
and reuses `consultation.once` beside task scratch. An optional journal records
the reservation and attempt. Keep the marker through interruptions. With no
permission for model calls, do the verification locally.

Luna investigates locally and reserves one consultation for the unresolved choice with the largest consequences. For example, when several deployment steps depend on a disputed compatibility rule, resolve that rule before reviewing individual edits. When a test filter clearly selected zero tests, correct the filter locally. If advice fixes ranking but breaks dependency tracking, reopen the dependency result and retest locally. A resumed task inherits the original allowance.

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

The bundle includes the [automatic detector](amp/SKILL.md#automatic-stall-detection). Default installs do not change hook settings. Pass `--hook-mode detect` or `--hook-mode all` to tools/install.py during install or upgrade to register one user-level PostToolUse command. Only all enables automatic Astra requests across projects. For an existing install use:

```sh
python -I -B "$HOME/.agents/skills/amp/scripts/install_hook.py" --mode detect
```

Choose the scope before installation. For automatic calls in selected working directories use `--mode selected --project PATH` and repeat --project as needed. Optionally add `--warlink ROOT` to recognize first-person grip issues there. Remove duplicate project registrations first. Review the command and enable the feature in Codex. The installer preserves other hooks and never grants trust. To change scope or uninstall, remove only the auto_amp.py entry in the user hooks.json first. Check the effective hook list after restart. Run `python -I -B tests/auto_amp.py` for offline regression tests.
