# AMP Swarm human validation

## Host capability and authorization

Can an authorized Codex Orchestrator manage a project unattended on Luna Medium with AMP?

1. In a disposable project, verify the selected model, installed AMP, workspace access and exact thread IDs. Inspect host tool permissions for creation and sends. Do not use a real project without the user's grant.
2. With explicit authorization, configure a separate scheduled management run. Read back its target, model, cadence and instructions. Confirm a completed scheduled turn can read the project journal.
3. Assign a fixer and independent reviewer to a small regression. Restart between handoff and review. Verify stale evidence is rejected, current evidence passes and capacity is released.
4. Exercise a direct stop, revoked grant, uncertain send and overlapping management runs. Confirm no unauthorized or duplicate actions. Verify existing Watch heartbeats remain thread-only.
5. Record the host, model, run IDs, journal references, observed result and any missing capability here after an authorized trial.

Success requires current-revision independent evidence, one owner, no duplicate sends, immediate respect for stops, and one completion update. A setup acknowledgment alone does not establish unattended operation.

## Observations and limits

Local fixture checks cover journal and policy behavior. Live host creation, cross-host messaging and scheduled management remain unverified until an authorized trial. No live activation is implied by installation. If a host lacks a required capability, record the specific gap and keep the affected action disabled.
