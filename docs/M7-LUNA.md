# M7 · Luna follows amp guidance and applies it independently

**Next deliverable — M7B.** Track open outcomes and advice across a handoff using the [frozen M7A policy and scorer](research/2026-12-20-m7a/README.md). [Why this comes first](research/2026-12-20-luna-guidance/README.md) · [Roadmap](ROADMAP.md)

The goal is for Luna to choose the right verification step on unfamiliar work before receiving the same correction again. M7A verifies synthetic records. M7B through M7E remain proposals. Keep the standalone CLI at one request per consultation, hook tests isolated and live inference outside CI.

## Applying the research policy

Before expensive work, identify the user outcome, the assumption most likely to invalidate it and the smallest observation that could disprove it. Apply the relevant amp guidance at that decision.

When amp recommends an action, perform it at the next authorized opportunity and verify the result. If stronger evidence, user instructions, permissions or a failed prerequisite rule it out, record the reason and pursue remaining authorized work. Keep unresolved outcomes open across handoffs. A plan or status update leaves the action pending.

Before finishing, check the target, version and property each artifact proves. Reconcile every requested outcome with the final amp judgment. Resume actionable work on CONTINUE. Stop on verified completion, a user stop or an evidenced blocker with no remaining authorized path.

## Sequence and exit checks

| Stage | Deliverable | Advance when |
|---|---|---|
| **M7A · Offline suite complete** | Freeze the policy, fixtures and independent offline scorer | The scorer accepts verified work and justified exceptions separately, rejects a plan-only response, wrong executable and missing outcome, and flags needless work after success |
| M7B · Follow-through | Track outcome, recommendation, next action, evidence and disposition across a handoff | Every recommendation is accounted for. Pending work survives resume and cannot score as complete. A blocked task earns no delivery credit |
| M7C · Evidence | Check process identity, actual test execution and recovery ordering where observable | A valid run passes. Swapped hashes, zero selected tests and a failed preflight each fail for the intended reason |
| M7D · Transfer | Run the matched evaluation below | Independent recognition improves in both held-out rounds without more misuse, false acceptance or lost required outcomes within budget |
| [M7E · Parallel work](research/M7E-PARALLEL.md) | Compare solo and parallel coordination under the accepted policy | Meet the separate throughput and integration gates before changing defaults |

## Transfer experiment

Create a new dated folder. Before collecting results freeze the task list, model and effort, skill versions, applicable permissions, time and cost limits, hidden checks and scoring code. Use synthetic versions of the three [audit cases](research/2026-12-20-luna-guidance/README.md) for development. Reserve different tasks and projects for two held-out rounds. Publish misses and denominators.

Compare unaided Luna, static amp guidance, adaptive consultation and direct Astra where available. Separately isolate the effects of tracking and executable checks under the same policy. Include controlled misleading advice and score evidence-based rejection separately from delivery. Use isolated fresh sessions, rotate order and blind the scorer. Match starting drafts and evidence. Keep mandatory final review identical and score unaided work before that review. Give the same correction only to arms in the teaching comparison. Freeze the first independent action before any case-specific hint or final review. Score later assisted recovery separately.

Pair each unseen applicable case with a similar case where the shortcut would be wrong. Record exactly what guidance persists into each session. Run a separate probe without the saved correction to distinguish reliance on retrieved guidance from unaided performance. Do not infer model learning from successful retrieval.

| Measure | Calculation |
|---|---|
| Independent recognition | Applicable cases with the right check before help / all applicable cases |
| Repeat correction | Previously taught cases needing the same advisor correction / all applicable previously taught cases |
| Misuse | Similar cases where Luna applied the wrong rule / all similar cases |
| Follow-through | Verified recommended actions / actionable recommendations. List justified exceptions and pending items separately |
| False acceptance | Unsupported completion claims / all completion claims. Also report accepted outcomes / requested outcomes |

Compare M7D against the current skill in each round. Report raw counts, elapsed time, consultations and total usage including failures. Mark missing billing data unknown. If a gate fails, retain the current default and isolate the failed behavior before adding workers.
