# AMP

[安装与升级](setup/README.md) · [English](README.md) · [参与贡献](CONTRIBUTING.md)

AMP 让一个智能体负责调查问题、完成修改并验证结果。日常工作无需运行 AMP 命令或配置账号。重要任务的结果和证据保存在本地 SQLite 数据库中。运行 `amp learnings` 查看项目经验，设置 `AMP_TELEMETRY=off` 禁用读写。

> 用 $amp 复现输入为空时的错误，修复后运行回归测试。

## 可选的 Astra 咨询

如果第二意见可能改变决策，请[审核问题并授权一次请求](skills/amp/SKILL.md#optional-astra-advice)。运行 `amp route` 可查看 AMP 将使用的服务。

| `OPENAI_API_KEY` | 服务 | 支持的输入 |
| --- | --- | --- |
| 已配置 | OpenAI API | 文本、PNG、JPEG |
| 未设置 | Codex 订阅 | 文本、PNG、JPEG、WAV |

密钥无效或请求失败时，本次咨询结束。AMP 不会自动重试或切换服务。

[离线示例](setup/README.md#try-it-offline) · [工作流对比](docs/research/2027-01-01-single-agent.md) · [更新日志](CHANGELOG.md) · [许可证](LICENSE) · [声明](NOTICE.md)
