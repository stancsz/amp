<p align="center">
  <img src="assets/baby-astra.jpg" width="640" alt="Baby Astra · astra宝宝 — a little star holding a sleeping moon">
</p>

# Baby Astra · astra宝宝

**When does one hint beat another try?**

一个 AI 卡住时，让它自己再试一次，还是请更强的模型点拨一句？

Baby Astra lets an agent ask one focused question, then apply and verify the answer itself. **M1 is an offline research preview.** The CLI simulates responses. You can explore real archived results without an account, API key or Rust installation.

[一起做实验](CONTRIBUTING.md) · [Report a case](.github/ISSUE_TEMPLATE/experiment.md) · [Roadmap](docs/ROADMAP.md)

## Replay 40 tasks

From the repository root with Python 3.10+ / 在仓库根目录运行：

```sh
python -X utf8 docs/research/2026-12-19-r56/replay.py
```

Look for `Retrospective self plus syntax correction [2] 38` on the last line. This checks the saved results and scoring arithmetic. It makes no model calls and executes no submitted patches.

In this [40-task study](docs/research/2026-12-19-r56/README.md), a second unaided retry reached 37 passes. A delayed hint reached 38. Fixing a missing JSON bracket locally also brought the retry to 38 in a retrospective check. We still need fresh cases to learn when a hint adds value.

**你遇到过 AI 反复尝试，直到有人点拨一句才成功的任务吗？** 欢迎带来一个能独立验证的小例子。提示没用、甚至帮倒忙的案例也欢迎。[查看参与方法和示例](CONTRIBUTING.md)。

## Try the offline CLI


```sh
cargo build --locked --offline
cargo run --locked --offline -- decide "Which approach?" --options A,B,C,D --provider fake
cargo run --locked --offline -- run --request tests/fixtures/decide.json --profile compact-v1 --provider fake
```

The first command after the build prints A. The last returns a JSON selection of C with one synthetic dispatch. The fixture deliberately uses the resolved context target to expose configuration mistakes. Neither answer is advice.

## Start here

- [CLI and v1 contracts](docs/CONTRACTS.md) · [Settings](docs/CONFIGURATION.md) · [Receipts](docs/TELEMETRY.md)
- [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md) · [Research](docs/research/2026-12-19-initial-pilot/README.md)
- [Skill boundary](skills/baby-astra/SKILL.md) · [Product review example](examples/product-review/SKILL.md)

Use stable Rust 1.89+ and Python 3.10+. Locked Cargo sources and their license files are under `vendor/`. Run `cargo test --locked --offline`, `python tests/contracts.py` and `python tests/archive.py`. Add `--schemas` to the contract suite with Python jsonschema 4.25.1 installed for independent Draft 2020-12 checks.
