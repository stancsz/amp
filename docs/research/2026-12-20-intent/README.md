# Does Luna finish the user's task?

20 December 2026. Hold the installed skill. The clearest improvement was case 12. After a progress question, revised Luna selected reopening and linking the promised export. Baseline Luna ended after producing it. Neither actually created a file in this study.

| Solver | Broad | Narrow | Exact | Median ms | Median input / output tokens |
|---|---|---|---|---|---|
| Installed Luna | 6/12 | 8/12 | 14/24 | 1392 | 6864 / 27 |
| Revised Luna | 9/12 | 8/12 | 17/24 | 1503 | 7477 / 27 |
| Direct Astra | 10/12 | 12/12 | 22/24 | 2278.5 | 178 / 21 |

## Interpretation

The other gains in cases 6 and 10 added checks of an already described chart and indicator. Discounting those two requirements narrows the Luna comparison to 16 versus 17. No broad exact matches were lost. Both Luna versions selected extra work on the dashboard and layout questions. Both honored the two pauses. All three omitted the timer fixture on the article task. The brief allowed a reading where an article already existed. All omitted comparing the already correct example on the transfer task.

Astra's final review supported holding rollout. The candidate now explicitly applies narrow scope before the keep-going question. That last edit postdates these scores. Require fresh execution on real artifacts before installation. Check that a scheduled draft survives reopening, a scored clip shows readable feedback and an export is actually delivered after a status request. Pair each with a narrow inspection and check for unwanted writes. Measure user corrections and assess final quality blind. Neither was observable in this action-selection pilot.

## Replay

Run `python docs/research/2026-12-20-intent/score.py` from the repository root. [Cases](cases.txt) contain state, broad and narrow requests, four actions A through D and two expected sets fixed before dispatch. [Results](results.csv) record leading action letters as sets, elapsed wall time and receipt token counts. Even IDs are broad. Arm IDs follow table order. Missing choices count as failures. Cases 15 baseline and 5 revised lack retained responses after abstention handling errors. They were never retried and are excluded from medians.

Each case used a fresh amp ask request through Codex at low effort, context 16000 and answer 220. Luna received installed or revised guidance with all guides. Direct Astra received no skill. Models were gpt-6-luna and gpt-6.3-astra. Solvers saw one request and four actions, with local checks assumed successful. They selected letters and described the result without tools. One sample per cell, rotating arm order and up to four concurrent calls. Timing includes contention. No solver selected an action outside the union of its paired keys. This proxy cannot prove authorization compliance or estimate real delivery rates.
