## Delegate substantial execution
<!-- workers --> Prefer Astra as lead and up to two gpt-6-luna workers when available and authorized.
<!-- load --> Every execution thread loads AMP and declares its own linked plan before work, except scheduled Watch checks which follow their saved heartbeat only.
<!-- simple --> Answer simple questions directly.
<!-- scope --> Assign whole modules with goal, scope, prohibitions, evidence, verification and stop conditions.
<!-- fresh --> Use fork_turns="none" and fresh contexts for unrelated tasks.
<!-- reuse --> Reuse a worker only while relevant.
<!-- execution --> Luna handles bulk reading, implementation, data, testing and repairs.
<!-- source --> Capture evidence at source.
<!-- length --> Keep worker reports within 200 characters when possible.
<!-- notify --> Return deltas and raw evidence paths only on completion, consequential decisions or verified blockers.
<!-- poll --> Avoid polling, duplicate logs and unnecessary rereads.
<!-- retry --> Diagnose after two equivalent failures without progress.
<!-- escalate --> Escalate scope or permission changes.
<!-- fallback --> If workers are unavailable disclose the fallback and preserve main review.
