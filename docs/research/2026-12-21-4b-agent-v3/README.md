# Astra guided tool plans for Gemma 4B

## Result

On this frozen 180 case unfamiliar task suite, Gemma 4 E4B with an Astra tool plan passed 179 cases (99.4%). Astra direct passed 180 (100%). The guided workflow was one case behind Astra direct, a 0.6 percentage point difference. On paired outcomes it had 0 wins, 1 loss and 179 ties; the paired bootstrap 95% interval for the difference was -1.7 to 0 percentage points.

Against Gemma direct, the tool plan workflow added 82 passes: 179/180 versus 97/180, a 45.6 point increase. The paired bootstrap 95% interval was +38.3 to +52.8 points. Plain retries reached 104/180 (57.8%), a Gemma tool agent reached 102/180 (56.7%) and Astra verbal hints reached 135/180 (75.0%). Structured, executable tool guidance produced the largest gain.

| Arm | Passes | Rate |
| --- | ---: | ---: |
| Gemma direct | 97/180 | 53.9% |
| Gemma generic retry | 104/180 | 57.8% |
| Gemma tool agent | 102/180 | 56.7% |
| Gemma tool agent with Astra verbal hints | 135/180 | 75.0% |
| Gemma with Astra tool plans | 179/180 | 99.4% |
| Astra direct control | 180/180 | 100.0% |

The task by task rate for the selected workflow was 30/30 in unfamiliar API tasks, 30/30 in document tasks, 30/30 in incident investigations, 29/30 in constrained planning, 30/30 in novel rules and 30/30 in stateful workflows. Astra direct passed 30/30 in every category.

## Workflow

Every final answer came from local Gemma. If Gemma's first trial failed, Astra could make up to three follow up calls. Each call returned a plan of up to eight exact calls to the simulated tools. The local harness executed those actions and gave Gemma the resulting observations. Gemma then wrote the final JSON answer. Astra was instructed not to provide final fields, selected IDs, answer objects or arithmetic results.

The validated route used 100 verified Astra plan consultations across 180 tasks. It used zero calls on 90 tasks, one on 83, two on four and three on three. The original run had marker collisions on `plan/04` and `plan/21`; both cases were rerun with isolated markers and passed. Two other no dispatch attempts on `api/04` and `workflow/04` were followed by successful later plan retries.

The direct control also needed a marker repair. Twelve Astra direct cases had inherited one shot markers and never dispatched, and one case abstained. Those 13 cases were rerun with isolated markers. All 13 passed, giving a clean 180/180 direct control.

## Suite and runtime

The suite has 30 synthetic cases in each of six categories: unfamiliar API use, unfamiliar document synthesis, incident investigation, constrained planning, novel rules and stateful workflows. Gold answers are independently derived and checked by the harness. The frozen task file SHA-256 is `ebb5c4fa3bb1528087254f239023b851d2004837b20b7c0607119247a8f66bc6`.

Gemma was served as `gemma4:e4b` through Ollama with an 8192 token live context and model digest `dc35e8d9c6061baa6f0fa870975ab6932e2542b579b13ea0f199fa4bb7300c9c`. Astra receipts identify `gpt-6.3-astra` through the Codex provider. Accepted model responses were checked for one dispatch, the served model and a non-synthetic receipt. The direct Astra recovery used new one shot marker paths.

## Audit and remaining miss

The first score was not ready to report. The old hint audit case folded strings, so it treated the valid tool argument `none` as the answer `NONE` and falsely rejected one Astra hint and three Astra plans for `plan/26`. The harness now checks the answer string exactly and includes a regression assertion for this case. We rechecked the saved guidance, executed its tool actions locally and asked Gemma to answer from those observations. The final score uses the replayed Gemma outputs. No additional Astra call was made for this repair.

Gemma still missed `plan/26` after all three saved tool plans were replayed. The plan queried the eligible tool categories and calculated negative deadline slack for the returned jobs, but Gemma answered with an ineligible ID instead of `NONE`. This is the only selected workflow miss. The result shows the remaining limitation is Gemma's final interpretation of explicit tool evidence, even when Astra's plan is executable.

The raw V3 run is preserved in `runs/run-v3.jsonl`. The false positive audit replay is in `runs/audit-repair-v3.jsonl`, the marker recovery runs are in `runs/marker-recovery-v3.jsonl` and `runs/astra-direct-recovery-v3.jsonl`, and the final merged score is in `runs/run-v3-final.jsonl` with its summary in `runs/run-v3-final-summary.json`. The trace still records nine incomplete attempts in the generic retry arm and two no dispatch plan requests on tasks that later passed. They are retained in the raw evidence.

## Checks

```powershell
python -B docs/research/2026-12-21-4b-agent-v3/agent_harness.py check
python -B docs/research/2026-12-21-4b-agent-v3/agent_harness.py score --output run-v3-final
```

The checker passed the frozen task and gold audit, safe calculator and tool checks, JSON repair checks and stateful workflow preconditions. Live inference is not part of CI. All evidence here comes from the synthetic harness and this pinned local model runtime; it does not establish performance on real desktop tasks or general unseen workloads.
