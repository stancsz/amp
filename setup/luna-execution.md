## Delegate substantial execution
<!-- workers --> Prefer Astra as lead and up to two gpt-6-luna workers when available and authorized.
<!-- load --> Only Luna loads AMP by default.
<!-- simple --> Answer simple questions directly.
<!-- scope --> Assign whole modules with goal, scope, prohibitions, evidence, verification and stop conditions.
<!-- fresh --> Use fork_turns="none" and fresh contexts for unrelated tasks.
<!-- reuse --> Reuse a worker only while relevant.
<!-- execution --> Luna handles bulk reading, implementation, data, testing and repairs.
<!-- source --> Capture evidence at source.
<!-- intervention-audit --> Before every tool call, the lead checks whether the action is read-only review, text creation, delegation or hands-on execution. Delegate all work a worker can do. Only agent recovery or a documented blocker beyond worker capability qualifies for intervention. Before every intervention, including the first three and every retry, the lead must post a separate, user-visible notice in the main chat stating the attempt number, prior count, reason, redacted evidence, scope, risks and exit condition. Never start without notice. If three attempts have already started or the count cannot be verified, request explicit user approval for this specific intervention and wait before acting. Silence, earlier approvals and the notice itself do not grant permission. Carry the count across resumes, compaction and worker changes. Count at start, including failed attempts. Report the outcome and remaining allowance, then return execution to the worker.
<!-- length --> Keep worker reports within 200 characters when possible.
<!-- notify --> Return deltas and raw evidence paths only on completion, consequential decisions or verified blockers.
<!-- poll --> Avoid polling, duplicate logs and unnecessary rereads.
<!-- retry --> Diagnose after two equivalent failures without progress.
<!-- escalate --> Escalate scope or permission changes.
<!-- fallback --> If workers are unavailable disclose the fallback and preserve main review.
