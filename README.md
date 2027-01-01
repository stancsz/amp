# AMP

**Amplify intelligence.**

AMP is an open-source research project and Rust toolkit for AI agents. Our goal is to help an agent solve more unfamiliar problems correctly with the same budget.

We study two ways to do that. One is to ask a stronger model for help at a critical decision. The other is to find decisions the agent should never have to make twice.

[Research](docs/NORTH_STAR.md) · [Installation](skills/README.md) · [CLI reference](docs/reference/CONTRACTS.md) · [简体中文](README.zh-CN.md)

## Dory 4B · Why choose the same tool twice?

An agent decides to read a file. The next step should be simple. Which file?

In our experimental controller, the model could still change its mind. It could select `read` in the first step and return `list` in the second. Both are valid operations. Together they make a request the controller has to reject.

We tested a small change with **Dory 2.0 4B** running locally on an Intel Arc Pro B60. Once Dory chose an operation, we restricted the next response to that operation. We kept the messages and decoding settings fixed within each pair and checked both responses with the original parser.

| Operation chosen | All operations allowed | Only the chosen operation allowed |
| --- | ---: | ---: |
| List files | 3/4 | 4/4 |
| Read a file | 1/4 | 4/4 |
| Search | 2/2 | 2/2 |
| Replace text | 1/2 | 2/2 |
| **Requests accepted** | **7/12** | **12/12** |

Every response was valid JSON. In all five rejected responses, Dory returned a different operation from the one it had selected.

**The distinction matters.** A request can pass the parser and still point to a missing file. This replay used 12 selected requests from a pool of 52, deliberately giving rare operations more weight. It bypassed AMP dispatch and ran no tools.

### Did Dory fix more bugs?

That remains open. The [original pilot](docs/research/2026-12-31-arc-dory-4b/README.md) compared Dory alone with Dory using AMP on the same five SWE-bench development issues. Each run had a limit of 24 model calls. No stronger model supplied solutions. An independent reviewer graded the submissions before learning which setup produced them.

**Both setups resolved 0 of 5 issues.** Each produced one patch that applied, and both patches failed the same test. Examining where the attempts broke down led us to the [paired replay](docs/research/2026-12-31-arc-dory-schema/README.md) above.

The next experiment is to run both versions of the controller on fresh issues under the same call limit. We would track how many requests pass validation, how many edits succeed and how many fixes pass independent tests. The last measure is the one that counts toward AMP’s goal.

## How AMP works

The standalone `amp` CLI gives an agent a way to request advice on one decision at a time. The agent selects the evidence, implements the change and checks the result against the original task.

| Step | Responsibility |
| --- | --- |
| Frame the question | The agent identifies a decision that could change the outcome and selects the evidence to share. |
| Review the inputs | `amp validate` checks the request offline. A review fingerprint can bind a later run to the same request, profile and attachments. |
| Request advice | `amp run` makes at most one provider request. A failed validation stops dispatch. The receipt records the outcome and dispatch count. |
| Verify the work | The agent tests the result locally. For a bug fix, that can mean showing that a regression test fails before the change and passes afterward. |

Use [AMP](skills/amp/SKILL.md) for solo work and [Swarm](skills/amp/delegation.md) team coordination. Swarm tracks ownership, evidence and handoffs. The host launches workers. [Watch](skills/amp/references/watch.md) monitors approved threads on a schedule only when separately requested.

[Architecture](docs/reference/ARCHITECTURE.md) · [Request profiles](docs/reference/CONFIGURATION.md) · [Media attachments](docs/reference/ATTACHMENTS.md) · [Receipts](docs/reference/TELEMETRY.md)

## Try the CLI

With stable Rust and the vendored dependencies, run the following from the repository root.

```sh
cargo run --locked --offline -- validate --request tests/fixtures/decide.json
cargo run --locked --offline -- run --request tests/fixtures/decide.json --provider fake
```

The first command checks a three-option request. The second returns a synthetic selection and a receipt. Inspect `contribution.option_id` and `receipt.synthetic` to see how a caller can identify a simulated answer.

Live consultation requires an explicitly configured provider. The Codex subscription and OpenAI API routes use separate credentials. See the [installation guide](skills/README.md) before enabling either route.

## Contribute a research case

Bring a task where an agent made a good decision but failed to carry it out. Include the intended action, what happened instead and a check that would distinguish a successful outcome. A minimal example that others can run locally is especially useful.

[Contributing](CONTRIBUTING.md) · [Research archive](docs/RESEARCH.md) · [Documentation](#documentation) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](NOTICE.md)

## Documentation

Both skills use Rust directly for substantive work even without hooks. Record checks and confirm COMPLETE. Swarm also verifies assigned revisions. The default [Stop warning](docs/range-stop.md) cannot block or restart a turn. See [CLI verification](docs/QA.md#amp-cli-acceptance-checks).

Our [North Star](docs/NORTH_STAR.md) is to discover where Luna benefits from Astra’s engineering judgment. Compare their plans, methods, patches, checks and recovery on the [same real task](docs/research/2026-12-20-workflow/FINDINGS.md).

### Start here

- [AMP Swarm visible work and status PRD](docs/AMP-SWARM-PRD.md)

- [Install and use amp](skills/README.md) · [Attach files](docs/reference/ATTACHMENTS.md) · [中文介绍](README.zh-CN.md)
- [Roadmap](docs/ROADMAP.md) · [Current milestone · Luna’s independent judgment](docs/M7-LUNA.md)
- [Blind spots from Project A and Lite Cowork](docs/BLINDSPOT.md) · [Research notebook](docs/RESEARCH.md)

### Technical reference

- [Architecture](docs/reference/ARCHITECTURE.md) · [CLI contracts](docs/reference/CONTRACTS.md) · [Profiles](docs/reference/CONFIGURATION.md)
- [Providers](docs/reference/PROVIDERS.md) · [Receipts](docs/reference/TELEMETRY.md)

### Experiments

[Three-benchmark AMP research plan](docs/research/2026-12-26-three-bench/README.md) covers SWE-bench Verified, OSWorld and GameDevBench 3D tasks. The pilot is designed and has not been run.


[Luna, Luna + amp and direct Astra on eight Rust tasks](docs/BENCHMARK.md)

[Community experiments](docs/research/EXPERIMENTS.md) · [Conditional parallel trials](docs/research/M7E-PARALLEL.md) · [Original pilot](docs/research/2026-12-19-initial-pilot/README.md) · [Caller QA](docs/research/2026-12-19-dogfood/README.md)

### Archive

These documents preserve earlier goals, proposals and results. Use the technical reference for current behavior.

- [Original North Star](docs/archive/NORTH_STAR.md) · [Preview product brief](docs/archive/PRODUCT.md) · [Pilot decisions](docs/archive/DECISIONS.md)
- [Post-preview checks](docs/archive/DEVELOPMENT.md) · [amp integration checklist](docs/archive/AMP-PLAN.md)
