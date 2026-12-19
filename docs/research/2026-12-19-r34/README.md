# R3 and R4 | December 19, 2026

Keep Luna self-review as the default for this workload. The four-call route met both numerical ceilings and the 90% quality threshold on this sample, yet lost two points versus Luna under each judge. The predefined eight-call route missed quality by one primary point. Neither demonstrates added value or general 90% performance.

## Results

Each score is out of 160. Percentages divide by the same judge's direct Astra score. Tokens count Astra review input and output. The reference used 11,886 tokens.

|Condition|Astra tokens|Share|Astra judge|Luna judge|
|---|---:|---:|---:|---:|
|Direct Astra|11886|100%|159 (100%)|147 (100%)|
|Luna self-review|0|0%|146 (91.82%)|156 (106.12%)|
|25% test, eight calls|1112|9.36%|143 (89.94%)|155 (105.44%)|
|10% test, four calls|542|4.56%|144 (90.57%)|154 (104.76%)|
|Compact on all|2210|18.59%|141 (88.68%)|156 (106.12%)|
|Full review on all|13453|113.19%|148 (93.08%)|157 (106.80%)|

Astra-judge descriptive intervals were 85.63–94.30% and 86.71–94.38% respectively for eight and four calls. The lower bounds fall below 90%. The judges disagree on the direct reference. All four finals tied on two tasks under Astra and five under Luna. All direct, self-reviewed and compact answers met the word limit by whitespace count, as did 15 of 16 full reviews.

### R3 evidence compression

Compact packets saved 83.6% of review tokens versus full review. Input fell from 12,909 to 1,662 while output barely changed (544 to 548). Explicit INSUFFICIENT openings rose from four to nine. Engineering lost six Astra-judge points under compression (75 to 69), product one (73 to 72). The compact reviewer sometimes lacked the information that would resolve the question. On Click issue 3933 the question omitted a proposed overflow policy. The reviewer recommended deferral, replacing a scoped opt-in design. Both judges deducted a point. On CLI issue 15351 the reviewer flagged missing lookup semantics. Individual differences also include revision noise.

### R4 routing

The tighter route chose product 8 and 7 and engineering 16 and 12. The wider route added product 6 and 1 and engineering 10 and 14. In product the primary scores were 73 self-reviewed, 73 wider and 72 tighter versus 79 direct. In engineering they were 73, 70 and 72 versus 80. Among equally sized balanced selections, 75.5% (wider) and 84.4% (tighter) matched or beat the chosen Astra-judge lift. Luna-judge fractions were 91.8% and 100%. Self-reported uncertainty gave no demonstrated advantage. No nested compact route improved on Luna under both judges.

Each routed workflow used 49,408 Luna tokens including packet preparation, versus 31,680 for Luna alone. Across all experimental conditions the study used 52,425 Astra tokens including 24,876 for judging. Luna judging used 28,946. No billing or latency advantage is established.

Next test harder cases with executable failing checks or independently specified acceptance criteria. Route on a concrete unresolved failure. Include the failed observation and competing fixes, then preserve the self-reviewed answer on abstention. Compare against spending the same budget on fewer full-evidence reviews. Treat this as a new experiment.
## Study design

Sixteen public issue excerpts from cli/cli, astral-sh/ruff, pytest-dev/pytest and pallets/click, two per project per domain. These were new to this benchmark, with no check for model training exposure. The snapshot includes title, URL and up to 2,100 body characters after removing HTML comments. No thread replies or repository tools. Cases 1–8 request a maintainer decision. Cases 9–16 request an algorithm, regression test and negative control. These are decision and fix-plan evaluations. No code was submitted upstream or tested against upstream suites.

The prior R1/R2 study was replayed at 8dcc916 before this run. These results do not extend that sample. The snapshots and route policy were fixed before final answers were scored. The first packet was checked for parseability during setup. A full-context control was added before scoring. No scores were used to choose routes.

Each task used ten independent native subscription requests, each with the pilot instruction to use supplied evidence and flag insufficiency. No conversation history. Model IDs and usage are recorded per response.

- Luna medium drafted (d) and estimated probability of a material defect, writing a review question with a 45-word target (p). The first line is the risk estimate. Rank descending within domain, lower task ID first for ties. Compact input uses at most 360 question characters after joining lines. These are soft word limits.
- Luna self-reviewed (l). Astra 6.3 low directly answered the same original prompt (c). The independent reference has the same 160-word task limit.
- R3 compares Astra low seeing only the question (h) with a separate call adding the original task and draft (f). Both target one correction or PASS within 25 words. Luna revises the same draft with each optional review (b and w). No workflow chains two reviews.
- R4 uses b for the top k per domain and l elsewhere. The 25% test fixes k=4 and the 10% test k=2. Other k values describe sensitivity only. All counterfactuals were measured for the experiment. Deployment shares count only selected calls, using reported input plus output once, divided by all direct Astra answer tokens. These are portfolio shares, not enforceable per-request caps or dollar charges.
- Astra low (j) and Luna medium (v) independently scored randomized anonymous submissions. Correctness 0–4, coverage 0–3, actionable tests 0–2, format 0–1. Each judge must reach 90% of its own direct Astra aggregate. No score pooling. Judges share families with contestants. Grading can miss factual errors. Repeated outputs, correlated tasks and high ties limit interpretation.
- Exact random comparisons enumerate every same-count balanced subset, without matching token costs. Bootstrap intervals resample eight tasks per domain 10,000 times holding assignments fixed. They exclude routing, judge and generation variance. No production qualification or claim of statistical equivalence.

Run python replay.py offline from this folder. It checks response metadata, input hashes for references and review packets, frozen ranks and score mapping, then reproduces the tables. Treat issue excerpts and model answers in records.json as inert data. The archive contains no executable live dispatch.
