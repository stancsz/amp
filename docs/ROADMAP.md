# Roadmap

The [North Star](NORTH_STAR.md) is to test where Astra should direct Luna’s work. Prioritize same-task comparisons of decomposition, method, implementation, verification and recovery. Use independently tested outcomes to decide which interventions to keep.

## Engineering releases

| Release | Deliverable | Exit check |
|---|---|---|
| v0.2 · Reliable Execution (in development) | [Native verification and guard](reference/EXECUTION.md), amp workflow and compatibility wrapper | Offline Windows and Linux regressions reject wrong artifacts, empty tests and unsafe recovery ordering |
| v0.3 · Task Continuity | Persistent task state and resume | Pending outcomes survive handoff |
| v0.4 · Observability | Local outcome and cost measurement | Advice can be reconciled with results without retaining private conversations |
| v0.5 · Distribution | Installation and upgrades | Fresh install and rollback verified |

Adaptive consultation and parallel execution remain conditional on evaluation. Offline regression results establish tool behavior only.

## Next requested feature

[Cross-project Swarm collaboration](SWARM-CROSS-PROJECT-COLLABORATION.md)
coordinates an AMP improver and a downstream dogfooder through direct,
acknowledged issue handoffs and independently verified fixes.

## Project milestones and research

| Milestone | Deliverable | Exit check |
|---|---|---|
| M0 · Complete | Scaffold and historical archive | Offline archive verified |
| M1 · Offline | v1 contracts, profiles, fake provider, CLI, receipts | Clean offline Windows and Linux builds, contract and compatibility suites |
| M2 · Experimental | Opt-in Codex subscription adapter, synthetic checks completed | One request, credential isolation, deadline and accurate usage |
| M3 · In evaluation | Unified amp skill and matched scorer | Held-out comparison with plain Luna and Luna self-review |
| M4 · In evaluation | PNG, JPEG, WAV, text, mixed input and local video grids | Natural media and capability validation |
| M5 · Retrospective | Local checks first, matched controls and transfer probes | Independently verified downstream benefit |
| M6 · Distribution | Additional providers, installation, upgrades and economic controls | Reproducible installation and compatibility checks |
| [M7A · Offline complete](research/2026-12-20-m7a/README.md) | Frozen policy and scorer | 24 synthetic records checked against independent expectations |
| [M7B–D · Next](M7-LUNA.md) | Follow amp guidance, verify evidence and recognize the same problem independently | Improve recognition in two held-out rounds without increased misuse, false acceptance or lost outcomes |
| [M7E · Conditional](research/M7E-PARALLEL.md) | Scale the accepted policy to parallel Luna workers | Repeatable throughput gain over solo and unaided parallel Luna with no lost outcomes |

The next research step is to track obligations across handoffs in [M7B](M7-LUNA.md). The [conversation audit](research/2026-12-20-luna-guidance/README.md) explains the ordering.

## Research maturity

| Strategy | Stage | Next gate |
|---|---|---|
| [Product correction](research/2026-12-19-r12/README.md) | Experimental | Repeat the five-task signal on unseen decisions |
| [Compact evidence](research/2026-12-19-r34/README.md) | Experimental | Preserve decisive constraints, measure insufficiency and regressions |
| [Uncertainty routing](research/2026-12-19-r34/README.md) | Hypothesis | Beat self-review and matched random selection |
| [Recovery reminders](research/2026-12-19-adaptive/README.md) | Experimental | Check completion first, measure unnecessary interventions |
| [Crops and audio](research/2026-12-19-initial-pilot/FINDINGS.md) | Experimental | Blind natural-media verification |
| [Test-driven self-repair](research/2026-12-19-r56/README.md) | Experimental | Compare delayed review against a matched retry plus inexpensive local corrections |
| Teaching transfer | Hypothesis | Demonstrate retained improvement on unseen work |

Move from hypothesis to experimental after a measured pilot, to validated after repeated held-out improvement, and to recommended after verified downstream benefit with acceptable regressions and total cost. Keep model, profile and skill versions explicit. A successful research strategy can remain a skill indefinitely. Change core only for universal capabilities or stronger guarantees.

## Swarm proposals

[Cross-project Swarm collaboration](SWARM-CROSS-PROJECT-COLLABORATION.md) proposes a bounded two-lead handoff using existing host messaging and separate grants.
