# AMP

[English](README.md) · [安装与升级](setup/README.md) · [技能说明](skills/amp/SKILL.md)

AMP 让一个智能体负责把任务做完。先明确验收条件，再调查问题、修改并运行相关测试。最后说明哪些结果已经验证、哪些仍有疑问。日常任务无需运行 AMP 命令、配置账号、记录日志或启动后台服务。

如果工作可能中断，在项目外保存一份简短的私人笔记，写明目标、上次验证的版本和测试、剩余约束及下一项检查。恢复工作时查看实际改动，重新运行受影响的测试。

## 安装

在仓库根目录执行以下命令。需要 Rust 工具链和 Python 3.10 或更高版本。安装后，日常使用只需要 Rust 可执行文件和一个技能。

```sh
cargo build --release --locked --offline
python -B tools/install.py
amp --version
```

已有安装请将第二条命令改为 `python -B tools/install.py --upgrade`。升级会备份旧版本，清理能确认属于 AMP 的旧钩子，并保留其他配置和私人数据。遇到自定义内容时会停止，等待人工检查。需要回滚时运行备份目录中的 `restore.py`。详见[迁移说明](setup/README.md)。

## 可选的 Astra 咨询

运行 `amp route` 查看当前选择。配置了 `OPENAI_API_KEY` 时使用 OpenAI API。仅在该变量不存在时使用 Codex 订阅。空密钥、鉴权失败、限流、超时或请求失败都会终止本次咨询，不会自动重试或切换服务。

两条通道都支持文本和 PNG、JPEG 图片。WAV 音频仅可通过 Codex 提交。选择 API 时，包含音频的请求会在发送前被拒绝。无法咨询时，继续完成授权范围内的本地工作，并说明证据缺口。

按[示例](examples/media.json)准备问题，设置 `AMP_SOURCE_REVISION`，检查问题和所有附件，运行 `amp validate --review`。获得授权后，仅为本次 `amp run` 设置 `AMP_AUTHORIZED_PROVIDER`，并提供审核摘要和独立的一次性标记。每次咨询最多发送一次。即使发生中断也要保留标记。详见[离线示例及完整流程](README.md#try-it-offline)。
