# AMP

AMP 包含一个编程智能体技能和一个 Rust 命令行工具。同一个智能体负责排查问题、修改代码并验证结果。下次在同一项目中工作时，它可以参考之前验证过的经验。

[安装与升级](setup/README.md) · [English](README.md) · [参与贡献](CONTRIBUTING.md)

## 在 Codex 中试用

[安装 AMP](setup/README.md) 后，重启 Codex，在项目中输入一项任务。

> 用 `$amp` 查明为什么搜索不到已归档的笔记。先写一个能复现问题的测试，再修复问题，并确认搜索结果仍然不包含已删除的笔记。

智能体应说明哪个测试最初失败了、做了哪些修改、实际运行了哪些检查，以及还有什么没能验证。日常使用只需在提示中调用技能，无需手动运行命令或配置 API 密钥。

## 项目经验

开始实质性工作前，智能体会核对已有经验是否仍然适用。完成后，它可以记录结果、证据和可复用的经验。例如，修改搜索索引时，应分别测试已归档和已删除的笔记。

在项目目录中运行以下命令，查看当前经验和某个主题的历史记录。

```sh
amp learnings
amp telemetry history search
```

命令行工具在本地以明文保存摘要，不会上传记录。请勿写入敏感信息。设置 `AMP_TELEMETRY=off` 可禁用读写。[管理或删除记录](setup/README.md#task-telemetry)。

## 可选的 Astra 咨询

如果第二意见可能改变决策，请[审核问题并授权一次请求](skills/amp/SKILL.md#optional-astra-advice)。运行 `amp route` 可查看 AMP 将使用的服务。

| `OPENAI_API_KEY` | 服务 | 支持的输入 |
| --- | --- | --- |
| 已配置 | OpenAI API | 文本、PNG、JPEG |
| 未设置 | Codex 订阅 | 文本、PNG、JPEG、WAV |

密钥无效或请求失败时，本次咨询结束。AMP 不会自动重试或切换服务。

[离线示例](setup/README.md#try-it-offline) · [工作流对比](docs/research/2027-01-01-single-agent.md) · [更新日志](CHANGELOG.md) · [许可证](LICENSE) · [声明](NOTICE.md)
