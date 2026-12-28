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
