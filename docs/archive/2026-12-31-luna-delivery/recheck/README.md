# Luna Medium delivery recheck, 31 December 2026

On these three tasks the final sample saved 73.042 seconds (33.3%), 474,951 tokens (48.4%) and nine actions (31.0%). Both sets passed 30 independent output checks.

| Task | Wall seconds old / final | Total tokens old / final | Actions old / final | Checks each |
|---|---:|---:|---:|---:|
| [Profile inheritance](../c.txt) | 60.731 / 44.763 | 308608 / 151942 | 9 / 6 | 2/2 |
| [Escaped CSV](../a.txt) | 84.599 / 43.461 | 354614 / 175986 | 11 / 7 | 6/6 |
| [Job resolver, regressions and report](../j.txt) | 74.028 / 58.092 | 318419 / 178762 | 9 / 7 | 22/22 |
| Sum | 219.358 / 146.316 | 981641 / 506690 | 29 / 20 | 30/30 |

Uncached input fell from 77,858 to 37,553 and output from 5,076 to 3,105. Total counts all input including cache hits plus output. Focus is estimated from completed commands and file edits. Each final run read the main guide and avoided fallback manuals. From the last output-producing action to turn completion, time fell from 47.245 to 30.396 seconds across tasks. This includes closing text and excludes verification inside the write command.

## What changed

- The first candidate took 200.149 seconds and 886,738 tokens but scored 28/30. It changed a global default instead of a stage override. The internal gate accepted its proof. Added scope and unaffected consumer checks to the guidance, removed redundant manual reads and clarified declaration reuse.
- Two interim runs confused the initial revision with an input path. They took 123.953 and 91.011 seconds. The helper now names the required stable file and rejects invalid paths before saving a plan.
- The next set scored 30/30 but took 249.546 seconds. Literal backslash-n separators in orders.csv triggered a parsing failure. Manual recovery consumed 102.717 seconds after the write. AMP now prompts for input format checks and supports recording one resolved routine failure with its attempt, diagnostic and retest through the same gate. The final data run handled the format immediately. A local fixture exercised recovery separately. Its live speed remains unknown.
- All final gates matched the saved revision. The old gate did not bind revisions. Shell exit codes can hide earlier failures. The final coding run incorrectly described the baseline assertion as passing in the same command that reproduced its failure. Post-fix tests and independent replay passed. Added a subsequent instruction to observe results before recording them. That wording was not retimed.

## Method and limits

Windows checkout a365c41 with local edits. Ran `codex exec --json -m gpt-6-luna -c model_reasoning_effort="medium" -s workspace-write -` in fresh isolated directories with identical prompts and fixtures per task. Confirmed model and effort from turn records. The baseline was the archived pre-focus installation. Each initial old/candidate pair ran concurrently. Later revisions ran separately with at most two processes at a time. The host guard stayed enabled throughout and its declaration guidance changed during tuning. Wall times sum per-process launch through exit. One observation per task per version, shared machine, variable cache and repeated tuning on the same fixtures limit generalization.

[All 14 observations](results.csv) include prompt and guide hashes. Run `python -B docs/2026-12-31-luna-delivery/recheck/replay.py` from the checkout to verify baseline and final artifacts offline. The optional `--all` includes every intermediate output and returns 1 for the preserved cbn failure. Replay executes the saved Python fixtures. Checks cover exact configuration and data outputs, resolver edge cases, regression tests and report fields. They do not grade private notes or establish quality on unseen work.
