# R1 and R2 | December 19, 2026

Test product decisions first. Five product tasks gained 7 points under Astra and 6 under Luna for 2,166 Astra tokens. That is 9.6% of the 30 independent answers' Astra budget. Routing only these five after seeing results gives 250/297 (84.2%) under Astra. It does not reach 90%. No sparse routing rule was validated.

## Paired results

Each triple lists Luna self-review, Luna with a correction, and independent Astra. Efficiency is assisted minus self-review points per 1,000 correction tokens. Each task has ten available points.

|Tasks|Astra judge|Luna judge|Hint tokens|Independent tokens|Efficiency Astra / Luna|
|---|---|---|---:|---:|---|
|1–6 Engineering|45/50/60|51/57/52|4846|4791|1.03 / 1.24|
|7–11 Research|47/49/50|50/50/50|6092|5901|0.33 / 0|
|12–16 Product|41/48/49|44/50/44|2166|1993|3.23 / 2.77|
|17–21 UI|42/46/50|48/49/44|4631|4481|0.86 / 0.22|
|22–25 Writing|31/36/40|36/36/37|1545|1430|3.24 / 0|
|26–30 Operations|37/39/48|42/48/43|4241|3979|0.47 / 1.41|
|All|243/268/297|271/290/270|23521|22575|1.06 / 0.81|

Astra scored 17 gains, 11 ties and two losses. The combination recovered 25 of 54 missing points. Its 90.2% ratio has an exploratory paired task bootstrap interval of 84.1–95.2% (10,000 draws). Luna judged its own original drafts at 262, self-review 271 and assistance 290. Its 107.4% ratio reflects a different grading baseline. Both judges belong to evaluated families. The second review added drafts and used different ordering and wording. Neither is human ground truth. Task reuse of source files, small groups, one run, ceiling effects and judge preferences limit inference. The bootstrap omits model variance and source clustering.

## Where the gains came from

- Product tasks 13–16 exposed specific missing constraints around redirects, partial totals, explanation delimiters and flag precedence. Short specifications made these inexpensive relative to the long report tasks. A full independent answer still used fewer aggregate Astra tokens in every domain.
- Engineering task 5 gained four primary points on interrupted reservations. Test code changes with executable acceptance checks next. Research task 8 already gave the correct rounded Wilson limits in both finals. Sending the full pilot report repeatedly offered little headroom.
- Writing task 25 went from 58 to 60 whitespace-separated words. Prefer a local counter for such constraints. Task 20 preserved the shipment key across answers. Use exact fixture checks for extraction.
- Five PASS reviews cost 4,413 tokens for zero primary wins and one loss (task 1 omitted the command). PASS is known only after paying. Different revisions can diverge even without useful advice.
- Task 30 lost three primary points. The hint correctly called for isolation. The revised script copied docs and README but omitted tests/archive.py, so its baseline cannot run as intended. Execution and verification remain separate from diagnosis.

Next freeze a new held-out set. Compare a compact invariant and disputed decision against the complete draft packet, keeping one review per condition and a local check after revision. Start with product contracts and coding. Include a no-call branch for locally testable conditions. Do not infer a causal effect for individual hints from single draws.

## Method and accounting

These are 30 newly authored work samples on Baby Astra source, docs, research and archived synthetic images. They are bounded artifact tasks, not 30 production incidents or live desktop sessions. No unrestricted agent tools, repository changes by subjects or general system qualification. The operation tasks produced scripts and runbooks. Generated code was not executed as a suite.

Frozen inputs preceded inference. The native subscription pilot adapter sent isolated requests with a common instruction to use provided evidence only and flag insufficiency. Luna medium drafted once (d), then separately self-reviewed (l) and self-reviewed with optional advice (b). Astra 6.3 low received the task plus draft for one highest-impact correction targeting 40 words or PASS (h). Independent Astra 6.3 low received the original task alone (c). Full denotes a direct answer within the same task limits. All visual calls received the same image per task from the initial pilot. Console encoding interruptions resumed from saved responses.

Astra low (j) assessed anonymous shuffled finals. After observing high Astra scores, Luna medium (v) assessed shuffled drafts and finals. Scores cover correctness 4, completeness 3, usability 2 and format 1. Run python replay.py offline to verify mappings and totals against records.json. Records include generated text as inert evidence. Do not execute submissions.

Input plus output including reasoning once. Hint input/output 22,203/1,318 versus independent 15,874/6,701. Draft 26,780 plus self-review 30,265 or assisted revision 30,981. Standalone arm totals including draft where applicable are 57,045 / 81,282 / 22,575. The experiment shared drafts once. Judge overhead 42,870 Astra and 60,479 Luna tokens is excluded from arm comparisons. Subscription charges and billing weights unknown. No claim about cost savings or latency parity.
