# Research notebook

Start with the [Luna guidance audit](research/2026-12-20-luna-guidance/README.md) and [M7 evaluation plan](M7-LUNA.md). Each row links to the methods, preserved inputs and observations. These are small studies with different workloads. Compare arms within a study.

For Astra/Luna creative preference transfer and an enforceable output gate, see the [taste transfer protocol](research/2026-12-20-taste-transfer/PROTOCOL.md), the [draft 48-case bank](research/2026-12-20-taste-transfer/case-bank/README.md), the [archived taste baseline](research/2026-12-20-taste-transfer/BASELINE.md), the [Astra creative-output profile](research/2026-12-20-taste-transfer/ASTRA-PATTERNS.md), and the [local dispatcher pilot](research/2026-12-20-taste-transfer/pilot.html). Archive observations are hypotheses; no participant study has been run.

| Question and evidence | What happened | What remains open |
|---|---|---|
| [Feature and installation audit](research/2026-12-27-feature-install-audit/README.md) | Local source, installed CLI and skill compared without inference. | Provider availability and hook execution remain unverified. |
| [Decision ownership](research/2026-12-20-ownership64/FINDINGS.md) · 64 assignments on eight upstream tasks | Returning test design to Luna raised joint passes from 1/8 to 4/8 on identical patches. Both reviewers missed both cases where every candidate failed. | Tests did not guide repairs. The [workflow](NORTH_STAR.md) needs fresh trials. |
| [Fresh Rust changes](BENCHMARK.md) · 28 sessions | Final frozen suites passed on 6/8 tasks for Luna, 7/8 with current amp and 8/8 for Astra. The candidate improved HTTP and tied on WAV. | No solver used live advice. Extra checks exposed missed regressions. Both defaults retained. |
| [M7A scorer](research/2026-12-20-m7a/README.md) · 12 synthetic pairs | Checks delivery, reporting, harmful advice and evidence freshness independently. | Live follow-through and transfer remain unmeasured. |
| [Luna guidance audit](research/2026-12-20-luna-guidance/README.md) · two histories | A review prompted full-frame verification. A written identity rule was overlooked elsewhere. | Independent transfer remains unmeasured. |
| [Recovery pilot](research/2026-12-20-luna-path-change/README.md) · 30 sessions | 29 deliveries accepted. All three final guarded runs verified identity first. | Small fixture cohorts, production benefit unknown. |
| [Pilot](research/2026-12-19-initial-pilot/README.md) · 53 text and media records | Three targeted edits used 82 output tokens against 218 for rewrites. | Small synthetic sample, limited natural media. |
| [Recovery](research/2026-12-19-recovery/README.md) · five paired simulations from three scenarios | Checklists improved timely reports from three to five and consumed more tokens. | Two pairs repeated the same case. No real repairs. |
| [R1/R2](research/2026-12-19-r12/README.md) · 30 work samples, two judges | A correction improved five product tasks by seven and six points across judges. | The promising subset was identified after scoring. |
| [R3/R4](research/2026-12-19-r34/README.md) · 16 issue excerpts, frozen routes | Compact review used 83.6% fewer review tokens. Both selective routes lost to self-review. | Some packets omitted decisive evidence. No upstream repairs tested. |
| [Adaptive](research/2026-12-19-adaptive/README.md) · 72 simulation trials | Short reminders earned 17/18 timely reports, only 17 total tokens below plain Luna. | Four prompts came after success. Repeated cases limit transfer. |
| [R5/R6](research/2026-12-19-r56/README.md) · 40 executable tasks | A retrospective local correction matched delayed hints at 38 passes. | Repeat with a predeclared syntax check and new failures. |

## Three-benchmark pilot

[Research protocol](research/2026-12-26-three-bench/README.md) aligns coding (SWE-bench Verified), computer use (OSWorld), and 3D game scenes (GameDevBench). The proposed four-arm pilot uses five tasks per suite and 60 attempts. Results are pending.

## Offline replay

From the repository root run `python -X utf8 tests/replay.py` with Python 3.10+. This runs the following checks in their respective folders. Use normal Python with assertions enabled. The checks verify archived results without live inference or executing submitted patches.

| Study | Command in study directory |
|---|---|
| Pilot | From repository root use `python tests/archive.py` |
| Recovery | `python score.py`, then repeat with arguments `repeat1` and `repeat2` separately |
| R1/R2, R3/R4, R5/R6 | `python -X utf8 replay.py` |
| Adaptive | `python audit.py`, `python verify.py`, `python check_real.py` |
| Taste transfer pilot | `python gate_test.py`, `python pilot_test.py`, `python analysis_test.py`, `python transfer_test.py`, `python case-bank/case_bank_test.py`, `python case-bank/schedule_test.py`, `python case-bank/review_page_test.py`, `python case-bank/analyze_reviews_test.py` |

A replay tests scoring against archived evidence. A replication needs new observations. [Plan a fresh comparison](research/EXPERIMENTS.md).

## Open questions

| Area | Question |
| --- | --- |
| Reasoning | When does comparing competing explanations beat another attempt at the first one? |
| Knowledge transfer | Can one well-timed hint improve a different model's solution? |
| Execution | Which decisions can a tool preserve without preventing a useful change of plan? |
| Collective intelligence | When does an independent worker add enough value to cover coordination costs? |
| Learning | Can a lesson from one failure improve performance on unfamiliar tasks? |
| Verification | Which checks catch plausible but incorrect results before delivery? |

## Dory on ARC

**Choosing an operation and completing a repair are separate problems.** In the [Dory pilot](research/2026-12-31-arc-dory-4b/README.md), both conditions solved 0/5 issues under a 24-call limit. No stronger model supplied solutions. An [offline replay](research/2026-12-31-arc-dory-schema/README.md) isolated a failure in the second step of tool selection. The replay used 12 selected requests and ran no tools.

The [follow-up](research/2026-12-31-arc-dory-lock-five/README.md) reused the five issues. A tool compatibility problem and missing end-of-run evidence excluded two pairs. Under an amended protocol, locking the operation eliminated mismatches in the remaining three pairs. Neither arm selected an edit. These results support a narrow claim about consistency and leave repair quality unresolved.

## Guidance and cost

[Small-model frontier audit](reviews/2027-01-01-small-model-frontier-audit.md) examines when to request and verify advice.

One proposed efficiency test asks whether Luna with assistance can reach 95% of direct Astra’s quality using at most 10% of its Astra tokens. This target remains unproven. Total cost must also include Luna and all other work.

## How we test a claim

1. Specify the hypothesis, baseline, budget, acceptance checks and exclusions before running. Reserve fresh tasks for confirmation.
2. Pair runs on the same starting state, tools and permissions. Change one factor where possible. Include the unaided model and account for every participant.
3. Grade final artifacts independently, blind to the condition where feasible. Distinguish missing evidence from a verified failure.
4. Publish a [dated study](research/) with reproducible inputs, versions, costs, gains, regressions and limitations. Preserve negative results and protocol changes.

Before changing a default, reproduce the benefit on fresh tasks and add a regression test for the behavior. Keep live inference out of CI.
