# amp

Invoke `$amp` in Codex or `/amp` in Claude Code. The host reads the entire bundle and combines the relevant checks. No specialist selection or separate installation is needed. The standalone `amp` CLI handles a single validated consultation when needed. Installing the skill grants no permission to send data.

## Install

For native checks and recovery, install the matching CLI from the repository root with `cargo install --path . --locked --offline`. Add `--features codex` if you also need the opt-in subscription adapter. Check `amp --version` and `amp guard --help` before upgrading the skill. The [local commands](../docs/reference/EXECUTION.md) require v0.2. The legacy Python wrapper delegates to the binary on PATH.

From the repository root, copy the whole [amp directory](amp/SKILL.md) into your host's skills directory. For Codex, run the following with Python 3.

```sh
python -c "from pathlib import Path; import shutil; shutil.copytree('skills/amp', Path.home()/'.agents'/'skills'/'amp')"
```

This refuses to overwrite an existing installation. When upgrading, back up the old `baby-astra` and six `baby-astra-*` folders outside discovery paths, including any host links. Update references to `amp/SKILL.md`. Start a fresh session and verify one entry named `amp`. To roll back, move amp outside discovery and restore the backups and links.

## Try it

- `$amp A deleted test target still passes CI. Prove the target ran.`
- `$amp Review the proposed JSON default against these two existing scripts.`
- `$amp Check whether the tutorial cue matches this recording and explain how to test the fix.`

The [video guide](amp/references/video.md) lists optional local dependencies. See [attachment limits](../docs/ATTACHMENTS.md) before preparing a request.

## 安装与使用

将整个 `skills/amp` 目录复制到技能目录，重新启动会话，输入 `$amp` 即可。每次调用都会综合所有指南，只执行与任务相关的检查。升级前将旧版七个目录及其链接备份到技能目录之外。安装不代表授权发送数据。
