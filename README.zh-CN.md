# AMP · Scale Intelligence

[English](README.md) | **简体中文** · [中文网站](https://stancsz.github.io/amp/zh.html)

**10 美元，能干完原来 1,000 美元的活吗？**

这是 AMP 想挑战的 100 倍成本效率。让 4B 小模型挑大梁，读材料、跑工具、做验证。只有卡在关键判断上，才花大模型的额度请它指路。

在 180 道合成任务中，本地运行的 Gemma 4 E4B 直接作答通过了 **97 道**，有了 Astra 的工具调用计划，通过了 **179 道**。每一道的最终答案都由 Gemma 写出。其中一半任务，它一次也没问 Astra。

[看实验](docs/research/2026-12-21-4b-agent-v3/README.md) · [安装 AMP](setup/README.md) · [参与贡献](CONTRIBUTING.md)

## 一起让 4B 挑大梁

**你手上还有哪些活，4B 做不好，只能花钱请 Astra 或 Fable 来做？** 这就是我最想攻克的问题。我的研发目标是让更多人用得起原本只有贵模型才能交付的结果。

- [把 4B 没做好的业务案例发给我](https://github.com/stancsz/amp/issues/new?template=4b-gap.md)。给一个脱敏的小例子，说清楚怎样才算合格、4B 配合 AMP 做错了什么。无需专门花钱跑大模型做对照。
- [一起测试修复效果](https://github.com/stancsz/amp/issues/new?template=collaborate.md)。用你的设备和模型复测，看看质量有没有达标、重试了几次、做成一单到底花了多少钱。
- [一起做研究](https://github.com/stancsz/amp/issues/new?template=experiment.md)。如果你有办法用更少的付费调用做到同样的效果，或者试过一条走不通的路，都欢迎分享。

我会在 Issue 里分享复现结果，跟进修复，再用你的案例验证效果。

## 这笔账怎么算？

假设你常用的模型平均每单花 1 美元，做完 1,000 单就要 1,000 美元。把预算压到 10 美元，一种分法是拿 5 美元让小模型跑完全部 1,000 单，剩下 5 美元留给 100 次关键咨询，每次 0.05 美元。

这是预算假设，并非实测节省额或厂商报价。真正要比的是**每交付一个合格结果要花多少钱**，本地算力、重试和返工都得算进去。下面的实验测了通过率，没测费用。

## 同一个小模型，怎么多做对了 82 道？

让 Gemma 再试，能多答对 7 道。提升最大的是让 Astra 在卡住时给出一份可执行的计划，告诉它**先用哪个工具查什么，再用哪个工具验证**。本地程序执行计划，Gemma 根据结果自己做判断。

| 做法 | 通过任务数 |
| --- | ---: |
| Gemma 直接作答 | 97 / 180 (53.9%) |
| Gemma 重试 | 104 / 180 (57.8%) |
| Gemma 使用工具，Astra 给文字提示 | 135 / 180 (75.0%) |
| **Gemma 作答，Astra 提供可执行的工具调用计划** | **179 / 180 (99.4%)** |
| Astra 直接作答 | 180 / 180 (100.0%) |

这 180 道合成任务涵盖文档汇总、故障排查、排期、陌生 API、理解新规则和多步骤操作。实验使用模拟工具，每道题最多可咨询三次。[看最后一道为什么错了，以及实验的局限](docs/research/2026-12-21-4b-agent-v3/README.md)。

## 今天装上 AMP，能做什么？

AMP 提供智能体技能和 Rust 命令行工具。模型和运行环境由你选择。安装包不含 Gemma，实验里的多轮指导也没有打包进来。

日常任务由你的智能体完成。它会检查结果，把有用的经验留在本机。遇到影响结论的难题，你可以先看它打算问什么，再授权向 Astra 发送**一次请求**。拿到建议后，智能体还得自己验证。

[安装 AMP](setup/README.md) 后重启 Codex，试试把这样的任务交给它。

> `$amp` 这两份销售报表的总额对不上。找出差额来自哪几笔订单，重新加总核对。如果退款口径有歧义，先把准备问 Astra 的问题给我看。

日常使用无需额外配置 API 密钥。你也可以用模拟回复[离线体验一次咨询](setup/README.md#try-it-offline)。

## 项目经验

运行 `amp learnings` 查看下次对话能用上的经验，用 `amp telemetry history` 查看每条经验的依据。

命令行工具在本地以明文保存摘要，不会上传记录。请勿写入敏感信息。设置 `AMP_TELEMETRY=off` 可禁用读写。[管理或删除记录](setup/README.md#task-telemetry)。

## 可选的 Astra 咨询

如果第二意见可能改变决策，请[审核问题并授权一次请求](skills/amp/SKILL.md#optional-astra-advice)。运行 `amp route` 可查看 AMP 将使用的服务。

| `OPENAI_API_KEY` | 服务 | 支持的输入 |
| --- | --- | --- |
| 已配置 | OpenAI API | 文本、PNG、JPEG |
| 未设置 | Codex 订阅 | 文本、PNG、JPEG、WAV |

密钥无效或请求失败时，本次咨询结束。AMP 不会自动重试或切换服务。

[离线示例](setup/README.md#try-it-offline) · [工作流对比](docs/research/2027-01-01-single-agent.md) · [更新日志](CHANGELOG.md) · [许可证](LICENSE) · [声明](NOTICE.md)
