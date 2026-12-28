# Decision checkpoints

Consult when a material choice survives local checks. Skip advice when a known check settles it, except for mandatory delegated taste and explicit authorized requests.

Before the first consequential action, rank decisions by the consequence of an error, dependent outcomes, uncertainty and cost of reversal. Start with the earliest decision that could invalidate later work. Record the deciding check and result in private task scratch.

## When to check

| Checkpoint | Action |
|---|---|
| Decomposition | Use the configured routine tier for a dependency check. Trace prerequisites and independent outputs before ordering work. |
| Delegated taste | Under the standing Astra-first mandate, obtain a fresh Astra decision for every material delegated creative choice. Preserve the choice and verify the artifact with the taste gate. |
| Commitment | Before committing to a consequential method or architecture, use Astra when local evidence cannot settle the choice. |
| Recovery | After two failures or 15 stalled minutes, use the routine tier to distinguish causes. Escalate consequential recovery to Astra when unresolved after the routine check, or after three failures or 20 stalled minutes. |
| Uncertain acceptance | Inspect the actual result before claiming success. Use Astra when a material acceptance judgment remains uncertain after local checks. |

A decisive local check can settle a choice except for mandatory delegated taste and explicit authorized consultation requests. Honor pauses, permissions, unavailable providers and the shared allowance. Continue independent work when a decision is blocked. Keep unknown dispatches spent until reconciled.

## Record and verify

Use the task's private SCRATCH.md and the same task ID on resume. New workspace scaffolds initialize checkpoints. Initialize an existing task explicitly with the CLI below. The checkpoint helper evaluates a structured event and records decisions with evidence. See its help for the current CLI.

~~~sh
python "<amp-skill-dir>/scripts/checkpoints.py" init --scratch SCRATCH.md --task TASK
python "<amp-skill-dir>/scripts/checkpoints.py" evaluate --scratch SCRATCH.md --task TASK --event EVENT.json
python "<amp-skill-dir>/scripts/checkpoints.py" record --scratch SCRATCH.md --task TASK --event EVENT.json
python "<amp-skill-dir>/scripts/checkpoints.py" audit --scratch SCRATCH.md --task TASK
~~~

Every kind needs at least one hashed evidence file. This example creates an event from an existing local file named dependencies.txt. Replace its contents with the actual observed dependency trace before running it in the task directory.

~~~python
from pathlib import Path
import hashlib
import json

source = Path("dependencies.txt").resolve(strict=True)
event = {
    "id": "decompose-export",
    "kind": "decomposition",
    "problem": "export order",
    "choice": "CSV first",
    "material": True,
    "local_check": "Trace the dependency file",
    "local_result": "PDF depends on CSV",
    "evidence": {str(source): hashlib.sha256(source.read_bytes()).hexdigest()},
}
Path("EVENT.json").write_text(json.dumps(event, indent=2), encoding="utf-8")
~~~

Use stable IDs and problem names across retries. For recovery record `failures`, `minutes`, `related`, `negligible`, `sol_failed` and `consequential` as applicable. Include the attempted action and observed result in the evidence file. For delegated taste set `delegated` and `material` to true. For inapplicable checkpoints give a reason and evidence. Never claim a local check settled mandatory taste or an explicit consultation request.

The offline evaluation returns a status and tier. When consultation is required, use the indicated tier with existing authorization, validation, one-use marker and shared budget. The default Codex routes routine to Sol and strong to Astra. Native OpenAI API routes can be configured independently with `AMP_ROUTINE_PROVIDER`, `AMP_ROUTINE_MODEL`, `AMP_STRONG_PROVIDER` and `AMP_STRONG_MODEL` for Sol or Luna and Astra respectively. Set the routine model to `gpt-6.2-sol` or `gpt-6-luna` and the strong model to `gpt-6.3-astra`, with both providers set to `openai-api`. Check the resolved configuration before dispatch and the actual served model from the receipt afterward. External endpoints require permission and text-only inputs.

After the original checkpoint dispatch, inspect the saved response and verify its advice locally. Bind the observation with `consult.py SCRATCH.md --decision-event EVENT.json --verify-response RESPONSE --observation "observed result"`. Use the original persisted response and the same event. The helper verifies the binding and records the receipt. A failed or inconclusive check keeps the outcome open.

The automatic handler can use a matching recorded decision in the task's auto-decision.json. Without one it gives a local reminder. The workspace checkpoint and delivery gate audit the recorded decisions for participating tasks. Inspect the delivered artifact directly and resolve open material judgments before reporting completion. See [Recovery](RECOVERY.md) for the recovery workflow and [AMP](../SKILL.md) for authorization and receipt rules.

## Delivery reports

Include the absolute path of the participating task's SCRATCH.md in the delivery report as its `scratch` field. The delivery gate audits the decisions bound to that file. Legacy reports without `scratch` remain unbound and cannot establish checkpoint compliance. Recheck them against the original task and attach the correct scratch path before claiming checkpoint coverage. Never invent evidence for missing decisions.

## Offline ask example

This packet illustrates the context for an authorized recovery consultation.

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Objective: Restore export compatibility.\nProposed approach: Compare the failing reader with the last passing reader.\nUnresolved question: Which experiment distinguishes a schema change from stale data?",
  "evidence": ["The current reader rejects the export.", "The previous reader accepts the same file."],
  "constraints": ["Use local copies only."],
  "payload": {}
}
```
