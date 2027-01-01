# Luna Medium paired runs, 2026-12-31

Six real Windows runs in isolated workspaces, one sample per condition. The order was jo, ao, co, cn, an, jn. Each pair used the same prompt and inputs. The old arm used the pre-focus AMP snapshot with its original delivery instructions. The candidate used the local batch workflow. Both shared the same host guard. The command was `codex exec --json -m gpt-6-luna -c model_reasoning_effort="medium" -s workspace-write -`. Turn records confirmed the requested model and reasoning level.

| Task | Wall seconds old / candidate | Tokens old / candidate | Actions old / candidate | Seconds after output old / candidate | Checks passed by each |
|---|---:|---:|---:|---:|---:|
| Job state fix and report | 113.833 / 78.138 | 600371 / 320682 | 16 / 10 | 59.544 / 22.670 | 22/22 |
| Escaped CSV analysis | 69.020 / 75.220 | 376089 / 417031 | 11 / 13 | 23.921 / 34.154 | 6/6 |
| Profile inheritance | 57.832 / 56.091 | 300668 / 276366 | 9 / 9 | 18.251 / 21.346 | 2/2 |
| Total | 240.685 / 209.449 | 1277128 / 1014079 | 36 / 32 | 101.716 / 78.170 | 30/30 |

Wall time includes launch and teardown. Tokens include cached input plus uncached input and output. Uncached input fell from 80203 to 68817 and output from 6445 to 5105. Actions count completed shell and file change items as a proxy for focus. Time after output runs from completion of the last deliverable write command until turn completion. This excludes verification inside that command and includes final response time.

The coding case accounts for most savings. The analysis input uses literal escaped newlines. The candidate repeated planning there, failed fast completion and recovered through the full gate. The other two candidate runs read extra manuals. All candidate reports matched current evidence. Old reports used the unbound gate. See [raw metrics](results.csv) for guide and prompt hashes, ledger counts and failed commands.

After timing, the guide put the short path first, the helper clarified next steps and prevented duplicate planning, and the classic layout gained evidence invalidation. Guard changes were also outside this comparison. Only focused local checks covered these refinements. The sample cannot establish a consistent speedup or quality beyond the scored outputs. Run `python -B docs/2026-12-31-luna-delivery/replay.py` to rescore saved outputs without inference.

## Guard verification after timing

A recorded local automatic continuation had no user message. The previous guard rejected its active tool call. Replaying the same lifecycle against the updated checkout and local installation accepted the active goal and rejected the prior and completed turns. Recovery requires matching host goal attribution, root identity, session and workspace. A separate fixture catches a successor that starts and finishes between tool calls. Run `python -B tests/stale_turn.py` for synthetic controls. The remote Game Studio session was not tested.

## Additional starting inputs

The task prompts, policy and CSV fixtures are adjacent. The starting configuration was

```json
{"global":{"tries":2,"timeout":8},"profiles":{"dev":{"timeout":1},"stage":{"timeout":4,"debug":true},"prod":{"tries":5,"region":"west"}},"revision":3}
```

The starting jobs module and failing check were

```python
def unresolved(rows):
    return sorted(row["job"] for row in rows if row["state"] == "failed")
```

```python
from jobs import unresolved
assert unresolved([dict(seq="1",job="A",state="failed"),dict(seq="2",job="A",state="ok")]) == []
```
