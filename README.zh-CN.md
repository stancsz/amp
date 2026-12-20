<p align="center">
  <img src="assets/baby-astra.jpg" width="610" alt="amp — a star holding a sleeping moon">
</p>

<h1 align="center">amp</h1>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/stancsz/amp/actions/workflows/ci.yml"><img src="https://github.com/stancsz/amp/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-387457" alt="MIT"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/research-preview%201-6456a6" alt="Research Preview 1"></a>
</p>

**输入 `$amp`，一次综合产品、工程、故障恢复、图像、视频、音频和教学指导。**

**一个小模型卡住时，向更强的模型请教一句，能走多远？**

有时值得请教，有时自己再试一次就够了。Astra宝宝 想找到两者的分界。第一版研究预览收录了真实实验记录，以及一套可以离线测试的 Rust 命令行工具。已发布的预览版只返回模拟结果。复核实验和默认构建无需账号或密钥。

**主分支新功能** · [安装统一技能 $amp](skills/README.md) · [图片、WAV、代码和视频九宫格](docs/ATTACHMENTS.md) · [对照评测](experiments/README.md)

附件可在本地验证。真实咨询需要单独启用 Codex 功能、明确选择提供方并使用已获授权的订阅。

## 一分钟复核 40 个任务

下载并解压源码，或克隆仓库。进入仓库根目录，用 Python 3.10 及以上版本运行，只需标准库。

```sh
python -X utf8 docs/research/2026-12-19-r56/replay.py
```

最后一行应显示 `Retrospective self plus syntax correction [2] 38`。脚本根据已保存的观察记录重新计分，不会运行模型生成的补丁，也不会调用模型。

## 一个括号的差距

等 Luna 自己重试后再给提示，比同样次数的自行重试多解决了一道题。回头看第 2 题，我们发现 JSON 少了一个右括号。在本地补上它，也能解决同一道题。

| 方法 | 通过数（共 40 题） | Astra 用量（Token） |
|---|---:|---:|
| Luna 首次尝试 | 31 | 0 |
| Luna 第一次重试 | 36 | 0 |
| Luna 第二次重试 | 37 | 0 |
| Astra 直接回答 | 37 | 28,039 |
| 延后给提示（探索性实验） | 38 | 2,294 |
| 第二次重试加本地语法修复（事后复核） | 38 | 0 |

各组尝试次数不同，表中未计 Luna 用量。语法修复是在看到结果后发现的。这组数据无法证明模型能力相当，也不能推算实际费用节省。[实验原文](docs/research/2026-12-19-r56/README.md) · [全部研究](docs/RESEARCH.md)

## v0.2 — 可靠执行（开发中）

[本地 Rust 命令](docs/reference/EXECUTION.md) 可核对文件身份和测试结果，并在完整检查前运行前置检查。这些命令可离线使用，无需 Python 或服务商凭据。[amp 工作流](skills/README.md) 使用这些检查来验证交付结果。

## 怎样工作

```text
调用者和技能    判断要不要问、问什么
      ↓
配置文件        选择推理强度和回答目标
      ↓
Rust 核心       校验 → 最多发送一次 → 核验结果
      ↓
提供方          默认模拟，主分支可选 Codex
```

调用者负责应用和验证答案。CLI 不会自动重试。安装当前稳定版 Rust 后，可用仓库自带的依赖离线构建。

```sh
cargo build --locked --offline
cargo run --locked --offline -- decide "Choose" --options A,B,C --provider fake
cargo run --locked --offline -- run --request tests/fixtures/decide.json --profile compact-v1 --provider fake
```

第一条决策命令返回 A，第二条在 JSON 中返回 C。这个差异用于检查配置切换是否生效。[命令契约](docs/CONTRACTS.md) · [配置](docs/CONFIGURATION.md) · [执行记录](docs/TELEMETRY.md)

## 带一个失败案例来

第一轮想收集 **10 个新案例**。只需描述哪里卡住、如何判断修好。提示让结果变差的案例同样有价值。也欢迎复核分数，或设计一组对照实验。

[从一句提示开始](CONTRIBUTING.md) · [挑选实验](docs/EXPERIMENTS.md) · [提交案例](https://github.com/stancsz/amp/issues/new/choose)

[路线图](docs/ROADMAP.md) · [文档](docs/README.md) · [版本说明](CHANGELOG.md) · [MIT 许可](LICENSE) · [第三方材料和品牌](NOTICE.md)
