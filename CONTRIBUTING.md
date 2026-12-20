# 一起做实验 · Join an experiment

**第一轮想找 10 个新案例。** 问题只有一个：在同样的失败现场，多给一句提示，能不能比本地检查后再试一次多解决一个问题？

We are collecting ten fresh, independently checkable cases. Can a single hint improve on a retry with local checks? English and Chinese reports are equally welcome.

[Six experiment briefs and a worked example](docs/research/EXPERIMENTS.md) · [Community expectations](CODE_OF_CONDUCT.md) · [Security](SECURITY.md)

## 只需一个案例 · Bring one case

在 GitHub 的 **Issues → New issue** 里选择 **Experiment · 实验记录**。没有模型权限也可以参加。写下一个可分享的小任务、一次失败和验证成功的方法。把你认为有用的一句话单独写出来。如果还没跑对照，请标记为「待验证」。

Choose **Issues → New issue → Experiment · 实验记录**. Share a small task, the failed attempt and an observable acceptance check. Keep the proposed hint separate. Mark untested cases as proposals. [Copy the template](.github/ISSUE_TEMPLATE/experiment.md) if the issue picker is unavailable.

**示例 / Example — hypothetical, untested**

- 任务 / Task — Explain how to run a test whose name contains spaces.
- 失败 / Failure — The command exits successfully but selects zero tests.
- 验收 / Check — Exactly one named test executes. Intentionally breaking that test causes the same command to fail.
- 提示 / Hint — Check what the shell passes to the test filter.
- 状态 / Status — Proposal. No results yet.

## 想跑对照？ · Run a paired trial

1. 先写验收标准，再看结果。Freeze the task, starting failure, local checks and pass criteria before either retry.
2. 把同一个失败现场复制两份。Give both arms the same model, effort, tools, starting evidence, local checks and one retry. Start each independently.
3. A 组自行修复，B 组只多一句提示。Give only B one extra hint. Record its source, including whether a person wrote it. Never pass the solution from A to B.
4. 用同一个检查验收。Report both outcomes, including ties and regressions. Record model versions, attempts, extra calls and token counts if known. Unknown usage stays unknown. A human hint tests the idea, not a model's ability to produce it.

M1 的 fake 输出不能用来证明模型效果。M1 provides no live inference. Running a live comparison is optional and may cost money. Use only tools and data you are authorized to use.

## 也可以只复核数据 · Replay only

Run the [README command](README.md) with ordinary Python (without -O). The final line should say `Retrospective self plus syntax correction [2] 38`. This checks archived data. It does not reproduce a live model run. If the result differs, include the commit, OS, Python version and sanitized mismatch in the issue.

**请只使用自创或获准公开的最小样例。** 不要贴原始对话、密钥、私有代码、个人信息或本地路径。Use original or shareable examples only. Remove credentials, private code, personal details, local paths and conversation logs. Do not execute untrusted submissions.
