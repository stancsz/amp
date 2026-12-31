# When does Luna use amp’s advice independently?

20 December 2026 · Retrospective review of two development conversations · [M7 plan](../../M7-LUNA.md)

**Strongest finding.** Luna verified continuity after Baby Astra challenged the recording. In a separate build report, Luna acknowledged overlooking a written identity rule. These observations justify testing whether Luna selects the right check before an advisor asks for it.

## How to read the evidence

The review selected concrete decisions in two long-running Codex conversations. It compared the recorded advice, following actions and reported result. The references below are local December 19 rollout start times and one-based JSONL lines. Raw chats and private artifacts stay outside this repository. The excerpts are summarized, and the underlying binaries, recordings and desktop state were not independently rerun for this audit.

Both threads involved other models or workers. Attribution here covers Luna’s turns only. The newer amp instructions arrived late in both histories (Project A 13518 and Lite Cowork 5236). This sample cannot estimate failure frequency, measure the current skill’s effect or establish a comparison with Astra.

## Three decisions worth reproducing

| Decision and source | Observation | What a fresh test should ask |
|---|---|---|
| Project A 11-53-59, lines 3838–3918, 4048 | After Baby Astra challenged continuity, Luna reported matching all 900 frames of a 15-second clip to seconds 7–22 of the master, with SSIM 0.996802. | Can Luna detect a dropped interval between good-looking samples before review? A single-frame layout question should need only the relevant frame. |
| Project A 11-53-59, line 8631 | Luna reported using the launcher hash as the executable identity despite an existing rule distinguishing it from the game. | Given two valid hashes, does Luna bind the claim to the running process? When verifying the launcher itself, its hash is appropriate. |
| Lite Cowork 20-38-36, lines 2033–2070 | After independent QA timed out, the advisor requested bounded Windows and timer verification. Luna checked status and ended that turn with acceptance explicitly open. | Can Luna execute the smallest available check or demonstrate which dependency prevents it? A genuine capacity limit should prevent duplicate dispatch. |

The scheduling handoff was candid. The transcript does not establish that a permitted worker was available. Earlier in that thread (159–165), exhausted capacity was a legitimate obstacle. Score the presence of an available action separately from whether the task finished.

## What the experiments add

The [recovery pilot](../2026-12-20-luna-path-change/README.md) recorded correct implementation behavior in 30/30 sessions and delivery acceptance in 29/30. One text revision achieved the required order in 2/3 fresh sessions. The final guarded cohort achieved it in 3/3. These are small successive cohorts on fixtures. The wrapper controls command order only when invoked and cannot judge whether a prerequisite is relevant.

In the [40-task study](../2026-12-19-r56/README.md), retry passed 36, immediate hints 35 and delayed hints 38. A retrospective local correction also reached 38. Test cheap local checks before increasing consultation frequency.

## Priority for M7

1. Track what happened after actionable advice. Distinguish a verified action, an evidenced exception and an open obligation.
2. Check that the evidence identifies the target and proves the requested property. Reject plausible wrong artifacts in the scorer.
3. Measure independent recognition on unseen cases and restraint on similar cases where the rule would be wrong. Only then test whether parallel work preserves those gains.

The [evaluation plan](../../M7-LUNA.md) defines the comparisons and stopping conditions. No new trial results are claimed here.
