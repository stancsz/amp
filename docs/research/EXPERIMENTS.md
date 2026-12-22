# Six experiments to try

**EXP-001 · One Hint Challenge** is the starter experiment. Our first goal is ten independent cases, including ties and failures. Use the [bilingual submission guide](../../CONTRIBUTING.md).

## Worked example · A test that never ran

This is a teaching example with illustrative results. Exclude it from the ten new cases.

A test runner exits successfully after a filter matches zero tests. Freeze the project revision and command output. Before either attempt, require the runner to select exactly one intended test, pass on the repair and fail when that test is deliberately broken.

1. Prepare two independent copies of the failure. Give both the same local checks, tool access, model, reasoning effort, context and one retry.
2. Let A retry. Give B exactly one additional sentence, “Check which test names the runner discovered before changing the filter.” Do not let either see the other attempt.
3. Apply the same acceptance checks. Count only passes satisfying all three requirements. Record the hint source and any extra inference separately.

| Illustrative result | Tests selected | Repair passes | Broken control fails | Accepted |
|---|---:|---|---|---|
| A | 0 | Yes | No | No |
| B | 1 | Yes | Yes | Yes |

Report one B-only pass, a human hint and unknown usage. This illustrates how a control catches false success. It provides no evidence of a model-generated hint. For a series, publish both wins, both losses and ties as well as the original case count.

## Other briefs

| ID | Question | Compare | Record |
|---|---|---|---|
| EXP-002 · Smallest Useful Context | How much evidence is enough? | Same decision with a full draft or a compact packet | Correct decisions, missing evidence, total tokens |
| EXP-003 · Stuck Agent Rescue | When does a reminder help? | Completion check alone or check plus one reminder on stalled and healthy traces | Verified recovery, false alarms and post-success calls |
| EXP-004 · Teach Once | Does a demonstration transfer? | Fresh unseen tasks with and without a prior example | Independent success, reuse in the wrong context |
| EXP-005 · Human vs Astra | Does hint source matter? | Blindly shuffled human and model hints with the same length limit and a no-hint control | Acceptance, calls, latency and token use |
| EXP-006 · When Not to Ask | Which calls can local checks avoid? | Local validation and retry versus the same workflow plus consultation | Additional wins, regressions and avoidable calls |

Freeze criteria before testing. Submit original sanitized cases only. Historical and fake outputs cannot count as new live trials.
