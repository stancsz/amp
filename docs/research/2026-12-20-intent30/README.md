# Checklist coverage on 30 historical intents

20 December 2026

**The revised skill covered 50 of 52 items earned by direct Astra on 18 held-out written tasks (96.15%).** The target was 95%. Across all 72 possible items Luna earned 65 (90.28%). The result supports this particular written comparison. General performance on live projects remains unknown.

| Cases | Guidance for Luna | Luna checks | Astra checks | Shared | Coverage |
|---|---|---:|---:|---:|---:|
| 1–6 development | Prior intent candidate | 20 | 17 | 14 | 82.35% |
| 7–12 development | Add comparable units, conditional totals and evidence boundaries | 17 | 19 | 14 | 73.68% |
| 13–30 held out | Also reconcile updates, check the subject and challenge omissions | 65 | 52 | 50 | 96.15% |

Different cases ran in each round. These figures cannot isolate a causal effect of the revisions. The first batch exposed missing cost per accepted result and missing conditional savings. The second exposed a stale handoff task, irrelevant auditing of the skill itself and weak scope checks. No further edits to the skill followed the held-out run.

## What passed and what failed

Each point is a specific (case, criterion) pair. Divide the number both earned by all points Astra earned. Extra successes cannot replace a miss. One more missed item would reduce coverage to 49/52 or 94.23%. Astra returned insufficient evidence on cases 5, 7, 13 and 19. The latter two contribute no reference points on the holdout. Luna earned 57/64 on the 16 held-out prompts with two substantive answers.

- Case 20 lost the last item because Luna's next test assumed cells 7 and 8 were diagonal. They are horizontal neighbors in row two.
- Case 29 lost the second item because Luna left early consultation possible despite a mandatory final reservation.
- Shared gaps include case 15, where both recommended what to keep instead of giving the user a selection interface, and case 17, where neither required integrated verification.
- In case 16 Luna distinguished screenshot progress from causal acceleration and required reopening the timed draft. In case 27 it proposed checking behavior with another window in front.

## Study boundaries

The author selected 30 distinct Codex chat intents from previews and summaries. The [cases](cases.txt) paraphrase those intents with constructed facts. For execution-heavy requests they evaluate a written subtask such as analyzing an experiment or producing a handoff. No private transcripts, actual desktop actions, historical binaries or live external lookups are needed. These are fresh prompts for the solvers, with familiar topics and some examples already mentioned in the skill. The author knew the cases, wrote the rubrics and scored the answers with randomized model labels hidden. Differences in style and completion logs could disclose identity. A separate Astra review checked the interpretation of totals only.

Each line contains the request followed by four pipe-separated checks fixed before generation. The models saw only the request and a common instruction to provide the finished answer in the user's language from supplied facts, without tools, in at most 105 words. Some answers exceeded that target. Length was outside the four checks. Credit requires substantive coverage without a contradiction on the item. Marking was manual. Empty responses received zero. Scores were recorded before decoding each batch.

Independent amp ask requests used Codex at low effort, context 16000, answer 500, once per solver and case. Luna received the complete skill and seven guides as evidence. Direct Astra received the common instruction only. No extra advisor was called by solvers. Runs alternated launch order with up to four requests in flight. Holdout median input was 7,781 tokens for Luna and 149 for Astra. Median provider times were 3,862 and 4,961 ms respectively. The rubric measures content only. These data establish neither cost savings nor an end-to-end speedup.

## Offline replay

Run `python docs/research/2026-12-20-intent30/score.py`. The [marks](results.csv) use one bit per criterion in listed order. The scorer verifies layout and recomputes intersections. With a private trial directory as an optional argument it also compares response hashes and packet identifiers against local records. It cannot independently grade meaning. No live calls run in CI.

Tested SKILL.md SHA-256 on disk was C47DF1E144D9A2338FCF3B79CE1CB93A72D94B12B3EF2762219C47CC8C6EFBF8. Keep the installed skill unchanged pending an independent run on unseen executable tasks with actual artifacts.
