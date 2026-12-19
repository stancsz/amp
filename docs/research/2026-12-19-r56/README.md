# R5 and R6 · 40 executable tasks

The primary policy missed recovery by one task. A later exploratory policy met all three targets, but its single extra pass over a matched retry was reproducible by correcting a missing JSON bracket locally. No incremental advantage over that inexpensive control was established. Keep test-driven self-repair first.

## Scorecard

The direct Astra reference passed 37 tasks and consumed 28,039 input plus output tokens. Luna passed 31. The seven tasks Astra passed and Luna initially failed were 2, 4, 8, 21, 23, 24 and 26. The gates require at least 34 passes, at most 2,803 Astra tokens and at least four of these seven recovered. Percentages compare pass counts with direct Astra, not the total of 40.

|Workflow|Passes / 40|Relative score|Astra tokens|Share|Recovered / 7|
|---|---:|---:|---:|---:|---:|
|Astra direct|37|100%|28,039|100%|Reference|
|Luna first|31|83.78%|0|0%|0|
|Luna first retry|36|97.30%|0|0%|4|
|Primary immediate hint|35|94.59%|1,959|6.99%|3|
|Luna second retry|37|100%|0|0%|5|
|Exploratory delayed hint|38|102.70%|2,294|8.18%|6|
|Retrospective syntax check plus second retry|38|102.70%|0|0%|6|

The primary hint rescued 4, 8 and 23 plus task 18, which direct Astra also missed. One unaided retry preserved all these gains and solved 21 too. The later policy kept those 36 successes and asked Astra only on 2, 10, 24 and 26. It added 2 and 24. The matched second unaided attempt added 24. Thus the system recovered six of seven, but only one pass differed in favor of the assisted branch. Among the three eligible tasks remaining after self-repair, delayed assistance recovered two versus one unaided. Results compare complete workflows with a single direct Astra answer. They do not compare equal compute or equal attempt counts to Astra.

For task 2 (empty input in replace), the delayed hint identified a missing outer array terminator. Applying just that character to the prior Luna patch passed all ten upstream tests. The same mechanical correction did not fix tasks 10, 21 or 24 at their malformed stages. The retrospective control retains first retry passes, accepts a locally corrected retry only after tests pass, and uses the already measured second unaided attempt otherwise. It produced exactly the delayed policy's pass set. This was a post-hoc check, not an independently validated routing policy.

The remaining failures were task 10 (random_product consumed the input before range validation) and task 26 (numeric_range lost membership for an inexact floating step). Astra also failed 10 and 18 and returned INSUFFICIENT for the pytest release decision on 27. The differing pass sets explain why relative performance can exceed 100%.

## R6 exploratory packet comparison

After primary scoring, each of the nine initial failures was independently retried from its original state in each condition. The prompt prioritized the issue, a failure excerpt, the attempted edit and original lines near its line numbers. Labels are approximate input targets using o200k_base and an estimated instruction allowance. Metered input averaged 106, 206, 406 and 744 tokens. Output is included in the budget. Larger controls intentionally test beyond the deployment budget.

|Target|Passes|Relative score|Hint tokens|Share|Recovered / 7|
|---|---:|---:|---:|---:|---:|
|100|35|94.59%|1,433|5.11%|3|
|200|33|89.19%|2,270|8.10%|1|
|400|35|94.59%|4,071|14.52%|3|
|800|36|97.30%|7,055|25.16%|4|

No immediate packet condition cleared all gates. Never pool the best answer per task. Single stochastic samples do not establish a monotonic size effect. All 191 responses together consumed 47,121 Astra tokens, including the 28,039 reference tokens and 19,082 research intervention tokens. The 8.18% figure describes one isolated policy. It excludes other experiments and Luna usage. The delayed path used 34,749 + 14,022 + 5,621 = 54,392 Luna tokens. The matched two-retry path used 54,721. No billing inference.

## Independent outcomes

|Tasks|First Luna|Self retry|Immediate hint|Direct Astra|Delayed hint|
|---|---:|---:|---:|---:|---:|
|12 historical fixes|8|10|10|11|11|
|8 implementation plus regression-test changes|7|8|8|7|8|
|8 release decisions|8|8|8|7|8|
|6 debugging fixes|2|4|3|6|5|
|6 browser workflows|6|6|6|6|6|

- Tasks 1–26 use distinct historical more-itertools commits. For each, package files from the parent failed and the fixed version passed the selected upstream regression classes (299 test executions across fixed controls, including repeated classes). The task provides a numbered excerpt around the changed region. Models return line replacements, checked against the parent with the upstream tests from the fixed commit. Multi-file tasks additionally require a new test file that fails on the parent and passes with the patch. Debug tasks include an initial traceback. Invalid JSON and overlapping edits fail. These are bounded repairs with localized context, not independent whole-repository investigations. Passing selected classes does not establish full-suite correctness.
- Tasks 27–34 are release-support choices derived from frozen PyPI wheel metadata before June 1, 2026. Python packaging checks version ordering, yanked status and interpreter compatibility on each shortlist. These decisions do not validate dependencies or installation. Tasks 35–40 execute structured actions in the TodoMVC ES5 app using Playwright Chromium with local assets. Verify filter, displayed rows, completion flags and underlying rows after returning to All. The actions are model-selected through an adapter, not native desktop operation. These applications of real software were authored for the benchmark.
- Every first-pass Luna failure was routed, without consulting direct Astra correctness. The same rejected answer and observed failure were given to both retry branches. Correct first answers were retained. No learned judge. First-pass models were gpt-6-luna medium and gpt-6.3-astra low, with the latter also providing hints. Model calls used isolated subscription requests. The two later analyses used the same tasks after outcomes were known. Only seven cases contribute to the primary recovery fraction. One task changes it by 14.3 percentage points. The sample is concentrated in one Python library. Do not infer general parity.
- Next test structured output validation, an automatic regression check and self-repair before spending Astra tokens. On fresh failures compare assisted and unaided second retries with identical local validation. Require incremental rescues beyond both controls.

## Evidence

Run python replay.py for a no-network audit of the archived prompts, call counts, results and score arithmetic. This does not execute submitted code. The first 98 and additional 44 scored outputs were independently re-executed with matching outcomes. The four syntax-only checks are stored separately in local.json. Upstream excerpts are covered by the accompanying MIT license.

The optional recheck.py executes stored patches in disposable Docker containers and browser actions on a local page. It requires the study environment, including the pinned local image ID, Python 3.11 inside Docker, packaging, Playwright and Chromium headless shell 1255. Run from the experiment directory with upstream (more-itertools Git history), todo (tastejs/todomvc at ff43b02e59dfa604386bb382034b2cd07c2bcd8a) and todo.css (todomvc-app-css 2.4.2, SHA256 9744ab180420e503eaa7e0c69c2a9a283ef68d99f9678cbb8167a7476aa2f04a). Supply --execute-in-docker explicitly. No model calls are needed.

## Timing evidence

Local UTC file timestamps in chronology.json put task generation at 08:51:13, the primary scoring and matching harness at 08:51:39, and first receipt creation at 08:51:40. The original primary harness is included as inert text. The first line of protocol.txt describes the primary plan. Later lines were appended for the size study and delayed intervention. These are local provenance records, not independently timestamped preregistration. The size study and delayed analysis are exploratory.
