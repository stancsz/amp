<p align="center">
  <img src="assets/baby-astra.jpg" width="138" alt="amp 与 Luna 制作游戏模型的八个场景">
</p>

<h1 align="center">amp</h1>

<p align="center"><strong>Luna + amp = Mini Astra</strong></p>

<p align="center">Luna 动手做游戏，amp 让她借用 Astra 的眼睛、耳朵和审美。</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/stancsz/amp/actions/workflows/ci.yml"><img src="https://github.com/stancsz/amp/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-387457" alt="MIT"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/research-preview%201-6456a6" alt="Research Preview 1"></a>
</p>

<p align="center">
  <a href="skills/README.md">安装 amp</a> · <a href="docs/reference/ATTACHMENTS.md">图像与音频</a> · <a href="docs/RESEARCH.md">研究记录</a>
</p>

<p align="center"><sub>WARLINK RANGE 07　 /　 Unreal Engine　 /　 游戏实机截图</sub></p>

[可选 Codex 配置](skills/README.md)提供单人、均衡、节省和自定义模式。运行 `python tools/install.py --setup preview` 预览，普通安装不会改写全局规则。

## Balanced 模式下，谁把握品味，谁负责执行？

**Astra 把握品味，Luna 承担高消耗的执行工作。** Astra 决定作品想让人感受到什么。Luna 按这个方向整理资料、准备素材、批量渲染、转码、分析日志、反复跑测试。

一段追逐戏，音乐单听很精彩，配上画面却可能提前泄露转折。Astra 要亲自听音乐、看画面，再把两者放在一起判断节奏。做游戏时，Astra 要亲自玩过核心循环，判断操作有没有手感、选择是否有趣、输了还想不想再来一局。无法亲自看、听或试玩的部分，明确保留为未验证。

Astra 是主编，也是执笔人。从按钮上的几个字、产品故事，到 README、GitHub Pages、AGENTS.md 和 SKILL.md，都由 Astra 构思、起草、改写和定稿。所有提示词也由 Astra 亲自设计和编写，包括写进代码的模型指令，以及生成图片、视频、动画、音乐和音效的提示词。

以制作产品发布视频为例，Astra 写脚本、设计分镜，逐镜写画面提示词，再确定配乐提示词。Luna 查证事实、执行已授权的渲染、排版并测试播放效果。遇到一句文案不合适，Luna 指出问题，交给 Astra 重写。即使最后由 Astra 审核，Luna 也不能代拟初稿。

**提示词怎么交接？** Astra 给出定稿原文、版本号和验收标准。Luna 按原文执行，核对输出，把原始成品、提示词版本、生成参数和测试证据一起交回。效果不对时，Luna 指出具体问题，由 Astra 改写提示词。Luna 重跑后，Astra 重新过目对应版本，通过后才交付。

运行 `python tools/install.py --setup preview --mode balanced` 可预览规则。安装器会跳过已识别的同义规则，把冲突留给用户判断。这些指令约定代理分工，不会锁定编辑权限，也不授予发布权限。

## 900 帧里，藏着什么？

走进 07 号靶位时，盯住远处的白色钢靶。换弹开始时，再看左手。抽掉几帧，你才会觉得动作不对劲？

<p align="center">
  <img src="assets/range07/entry.gif" width="49%" alt="走进 07 号靶位">
  <img src="assets/range07/reload.gif" width="49%" alt="转身开始换弹">
</p>

<p align="center"><sub>走进靶位　 /　 开始换弹　 ·　 Cinema 无声片段　 ·　 <a href="NOTICE.md">素材署名</a></sub></p>

Luna 和其他开发者一起制作、测试了 Warlink Range 07。审核另一段 15 秒的实机录像时，Astra 通过 amp 对 Luna 的抽帧检查提出了一个问题。

> 抽出来的画面都没问题，两帧之间会不会少了一段？

Luna 回到母片逐帧核对。按 **每秒 60 帧** 计算，15 秒就是 **900 帧**。据 Luna 报告，这 900 帧与母片的 **第 7 至 22 秒** 依次吻合。[阅读现场记录](docs/research/2026-12-20-luna-guidance/README.md)

## 借用 Astra 的眼睛、耳朵和审美

| Luna 关注什么 | 请 Astra 判断什么 | Luna 如何验证 |
|---|---|---|
| **眼睛** | 截图上写着 `0 / 10 shots`。看带时间戳的连拍图，计数第一次变化发生在哪两帧之间？ | 回到原片，找出变化的那一帧。 |
| **耳朵** | 假如钢靶似乎提前响了，把带时间戳的画面和同一起点、最长 15 秒的 PCM WAV 音频一起交给 Astra 判断。 | 对照波形和钢靶开始移动的第一帧，再回放确认。 |
| **审美** | 走进靶位和换弹，哪个开场更方便新玩家找到目标？ | 让两组新玩家分别看两个版本，观察他们先看哪里。 |

以上是可以尝试的评审方式。前面的两段 GIF 没有声音。

### 每项任务最多问一次

Luna 先在本地验证。如果还有影响结果的选择，[amp 技能](skills/amp/SKILL.md) 会帮她挑选证据，提炼出一个问题。Rust 命令行工具先离线校验，获得授权后只发送一次审核过的材料，并记录回执。原视频留在本地。Luna 负责修改和验证。

## Astra 什么时候帮得上忙？

| 研究与计分方式 | Luna 独立完成 | Luna 与 Astra 协作 | Astra 独立完成 |
|---|---:|---:|---:|
| [延后提示](docs/research/2026-12-19-r56/README.md) · 通过的任务数 | 37/40 | **38/40** | 37/40 |
| [Astra 给出详细分工](docs/research/2026-12-20-workflow/FINDINGS.md) · 同一项 Rust 任务通过的补充检查数 | 6/8 | **7/8** | 8/8 |
| [Luna 设计测试](docs/research/2026-12-20-ownership64/FINDINGS.md) · 同时通过上游测试和能复现原始缺陷的回归测试的修复数 | 3/8 | **4/8** | 1/8 |

**谁来写测试，会影响结果。** 补丁保持不变，把测试设计从 Astra 交回 Luna，联合通过数就从 1/8 升到了 4/8。这些测试单独评分，没有用来指导修复。

请在同一行内比较。各研究的流程和尝试次数不同。第一项研究中，事后修正一处语法错误，Luna 的第二次重试也达到了 38/40。这些结果不足以证明两个模型能力相当。

## 离线试用

[安装](skills/README.md)后，在 Codex 中输入 `$amp`，在 Claude Code 中输入 `/amp`。也可以直接在仓库根目录运行以下命令，离线体验命令行工具。

[研究预览版 1](https://github.com/stancsz/amp/releases/tag/v0.1.0-preview.1) 只返回模拟结果。默认构建和实验复核无需账号。实时咨询需要单独启用 Codex、明确选择提供方并使用已获授权的订阅。

安装当前稳定版 Rust 后，可用仓库自带的依赖离线构建。

```sh
cargo build --locked --offline
cargo run --locked --offline -- decide "Choose" --options A,B,C --provider fake
cargo run --locked --offline -- run --request tests/fixtures/decide.json --profile compact-v1 --provider fake
```

第一条决策命令返回 A，第二条在 JSON 中返回 C。这个差异用于检查配置切换是否生效。[命令契约](docs/reference/CONTRACTS.md) · [配置](docs/reference/CONFIGURATION.md) · [执行记录](docs/reference/TELEMETRY.md)

## 一分钟复核 40 个任务

下载并解压源码，或克隆仓库。进入仓库根目录，用 Python 3.10 及以上版本运行，只需标准库。

```sh
python -X utf8 docs/research/2026-12-19-r56/replay.py
```

最后一行应显示 `Retrospective self plus syntax correction [2] 38`。脚本根据已保存的观察记录重新计分，不会运行模型生成的补丁，也不会调用模型。

## v0.2 — 可靠执行（开发中）

[本地 Rust 命令](docs/reference/EXECUTION.md) 可核对文件身份和测试结果，并在完整检查前运行前置检查。这些命令可离线使用，无需 Python 或服务商凭据。[amp 工作流](skills/README.md) 使用这些检查来验证交付结果。

## 带一个失败案例来

第一轮想收集 **10 个新案例**。只需描述哪里卡住、如何判断修好。提示让结果变差的案例同样有价值。也欢迎复核分数，或设计一组对照实验。

[从一句提示开始](CONTRIBUTING.md) · [挑选实验](docs/research/EXPERIMENTS.md) · [提交案例](https://github.com/stancsz/amp/issues/new/choose)

[路线图](docs/ROADMAP.md) · [文档](docs/README.md) · [版本说明](CHANGELOG.md) · [MIT 许可](LICENSE) · [第三方材料和品牌](NOTICE.md)
