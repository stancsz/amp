# Pick one skill · 按需选一个技能

Each folder stands alone. The CLI never loads a skill or scans this directory. Install only what you need. Most developers can start with engineering. Choose product for a disputed decision or recovery for an actual stall. The general skill is optional.

| Skill | Use it when | Stop before a call when |
|---|---|---|
| [baby-astra](baby-astra/SKILL.md) | One small contribution could change the next action | A cheap check settles it |
| [product](baby-astra-product/SKILL.md) | A default, opt-in or compatibility choice is unresolved | A documented user promise decides it |
| [engineering](baby-astra-engineering/SKILL.md) | A fix needs a discriminating negative control | A local test identifies the repair |
| [recovery](baby-astra-recovery/SKILL.md) | Repeated attempts produced the same evidence | Success is verified, access is blocked or progress is healthy |
| [visual](baby-astra-visual/SKILL.md) | A screenshot or [video grid](baby-astra-visual/references/video.md) could resolve a dispute | The relevant pixels are missing |
| [audio](baby-astra-audio/SKILL.md) | A short listening comparison is needed | Timing can be measured directly |
| [teach](baby-astra-teach/SKILL.md) | A learner needs an example and a transfer test | The learner can already solve it independently |

## Use without installing

Open the one SKILL.md that matches your task. Copy its example JSON to a local packet and run `babyastra validate --request packet.json`. The visual skill loads its video reference only for video tasks. None of these instructions authorizes sending data.

## Install one in Codex

From the checkout root, choose one folder below. This command copies only that folder to your personal skills directory and fails if already present. Start a new session after installing. For another host, copy the same folder to that host's documented skill location.

```sh
python -c "from pathlib import Path; import shutil; name='baby-astra-engineering'; shutil.copytree(Path('skills')/name,Path.home()/'.agents'/'skills'/name)"
```

Invoke `$baby-astra-engineering` with a failing example and the intended invariant. For example, “A deleted test target still passes CI. Find the smallest check that proves the target actually ran.” Keep the final verification local.

## 只安装需要的技能

复制一个完整目录即可，专用技能不依赖通用技能。工程任务先检查失败样例和反例，产品任务保留默认行为与兼容承诺，卡住时先确认是否已经完成。视频按需读取九宫格指南。发送任何材料前，先确认授权范围。
