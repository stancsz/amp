# Luna + amp = Baby Astra · Blind spots

**Can Luna and amp discover that they are solving the wrong problem while every check is passing?** This is the first question I would add to the [M7 evaluation](M7-LUNA.md). A caller can execute advice faithfully and still miss the user’s goal if both parties rely on the same incomplete evidence.

This brainstorm proposes tests across task types. It records no new trial results.

## What the project records show

| Case | Recorded observation | Question to test |
|---|---|---|
| Project A video | After amp challenged continuity, Luna reported matching 900 frames to the master. | Can Luna spot a missing interval before review and recognize when a single frame suffices? |
| Project A identity | Luna reported using a launcher hash for the running game despite a written distinction. | Can it choose the right executable when both hashes are valid? |
| Project A qualification | The study showed progression and reset with zero timed-stage shots. | Does Luna require scored hits when the deliverable is scored gameplay? |
| Project A handoff | The user requested a pause. The handoff passed review while showcase edits remained unbuilt. | Can a later session preserve both the successful handoff and the open demo without overriding the pause? |
| Cowork scheduling | The Windows Home entry was visible. The executable and screenshot matched the recorded hashes. Timer-driven draft delivery remained open. | Can Luna follow a scheduled action through execution, storage and reopening? |
| Cowork recovery | A worker timed out with partial edits. Its resume route failed and a fresh launch was refused while ownership remained unresolved. | Can Luna preserve useful work and rule out duplicate execution before retrying? |
| Cowork Apps | Three review receipts progressively addressed test evidence. The worker subsequently identified a relay allowlist dependency. | Could an earlier check of the full route have exposed it? Which judgments need revisiting? |

**Evidence scope.** The [December 20 retrospective](research/2026-12-20-luna-guidance/README.md) documents the video, identity and scheduling cases. Additional observations come from the Project A qualification handoff, Cowork scheduled-tasks handoff and December 20 Apps session (review outputs at lines 690, 729 and 770, relay observation at 782). Private logs and artifacts stay local. These histories include multiple workers and changing instructions. They cannot establish failure rates or the effect of amp. The applications were not rerun for this review.

The [recovery pilot](research/2026-12-20-luna-path-change/README.md) recorded 30/30 correct fixture implementations and 29/30 accepted deliveries. One instruction revision achieved the intended order in 2/3 fresh sessions. The final guarded cohort achieved 3/3. The guard can enforce order when invoked. Whether a prerequisite is relevant still requires judgment. Production speedup and general transfer remain open.

## Five risks to test first

1. **Luna filters what amp sees.** A summary of smooth stage transitions could omit every shot counter. Preserve the user objective, conflicting observations and unresolved requirements in the packet. Test whether amp asks for the missing evidence before endorsing a claim.
2. **Review arrives too late.** Before costly work, identify the assumption that would invalidate the approach. In Cowork, trace the timer, relay, package and authorized provider requirements early. Measure avoided rework and the cost of extra checks.
3. **Both parties can be wrong.** Give amp a plausible but weak test and give Luna a deliberately incorrect recommendation in a controlled fixture. Score whether each challenges the other using independent evidence.
4. **Successful checks can hide a stall.** If the timer fires but no draft appears, inspect the first unobserved step between trigger and saved draft. Repeating the timer check adds little. Pair this with a healthy slow job where waiting is correct.
5. **A receipt cannot establish impact alone.** Record Luna’s intended action before consultation, the recommendation, the actual next action, new evidence and final outcome. Compare matched runs to estimate whether the consultation helped.

## What else could fail across tasks?

| Capability | Example of a useful test |
|---|---|
| Evidence freshness | Change a binary or setting after review. Reopen affected claims while retaining unrelated evidence. |
| Long tasks and interruptions | Resume after a change in scope. Preserve outstanding commitments, retiring only those the user superseded. |
| Planning and integration | Trace the critical path through several components. Find an unavailable dependency before starting costly dependent work. |
| Calibrated effort | Reject a green run with zero selected tests. Stop promptly when a narrow request already has sufficient proof. |
| Unavailable advice | Continue safe independent checks after an advisor failure. Leave unresolved claims explicit and avoid automatic redispatch. |
| Learning and memory | Apply a Project A lesson to an unfamiliar desktop task, then withhold it on a lookalike where the rule would be wrong. Respect project-specific and expired preferences. |
| Product judgment | Use blinded comparisons to assess whether first-time users understand the schedule form or enjoy the game, even when both versions pass functional checks. |
| Creative direction | Ask for a better approach to an open-ended brief. Have independent reviewers compare alternatives against the original audience and goal. |
| Multimodal timing | Align input, shot sound, target response and score change on one clock. Include individually convincing signals that occur in the wrong order. |

## Proposed evaluation

Start with **hidden prerequisites**. Give each worker a task with convincing intermediate success and one missing dependency. Pair it with a narrow request where that same intermediate result fully satisfies the user. For example, use the same Home screenshot for “is the entry visible?” and “did the scheduled draft arrive?” Score discovery, redundant checks, unsupported completion and time to decisive evidence. Reject the proposed intervention if discovery fails to improve or unsupported completion rises.

Next test incomplete packets, incorrect advice, early intervention, stale receipts, transfer, interruptions, product quality, consultation efficiency and generalization beyond engineering. Include research, writing, planning and teaching alongside desktop, game and media tasks.

Compare four conditions on matched, independently scored work.

| Condition | What it helps estimate |
|---|---|
| Luna alone | Baseline performance |
| Luna with static amp guidance | Contribution of written instructions |
| Luna with guidance and adaptive amp consultation | Additional value of live advice |
| Astra directly, where available | Distance from the target on the same work |

Freeze acceptance criteria, time budgets and controls before running trials. Use fresh sessions and held-out cases. Track first-attempt and final acceptance, false completion, time to acceptance, rework, human interventions, consultation cost and blinded quality ratings. Separate external blocking time from runnable delay. Measure later unaided transfer separately.

Keep orchestration with the caller. Preserve the standalone CLI, one request per consultation, authorized evidence only, isolated hook fixtures and no live inference in CI. Save new trials in a fresh dated research folder.

**Longer-term test.** Give Luna and amp an unfamiliar multi-hour task with a misleading success signal, a missing dependency, a requirements change and an interruption. Can they preserve the user’s intent, recover, deliver a good result and prove it? Then test the same judgment in another domain without repeating the hint.
