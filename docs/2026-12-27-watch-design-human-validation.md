# AMP Swarm human validation

## Observed live Codex trial

An authorized local trial created three persistent conversations for the Orchestrator, Engineer and QA. Four heartbeat turns covered initial review, two checks during work and completion. The plan reached the Engineer, who proposed a dependency guard. QA passed the three specified cases and the verdict reached the Orchestrator. The journal recorded independent verification and completion.

This trial exercised a proposal review. It did not independently execute a code fix in the worker threads. The scheduled unattended service and ChatGPT cross-host delivery remain unverified. Installation does not activate scheduling.

## Repeat and validate

1. Use a disposable project with authorized Codex access, Luna Medium and AMP installed. Confirm the three named threads and project journal.
2. Run the runtime with an authorized bounded grant. Inspect the worker proposal, independent QA result and feedback in the corresponding threads.
3. Confirm heartbeat results during work and after completion. Check that completion records one verified revision and releases capacity.
4. For unattended operation, separately authorize a scheduler and verify a scheduled run can access the workspace. Check restart recovery, direct stops, grant revocation, uncertain delivery and overlapping runs.
5. Confirm existing Watch heartbeats remain thread-only. Record observations and any unsupported host capabilities privately.

Success requires evidence for the current revision, a single owner, no duplicate sends, respect for stops and one completion update. Keep cross-host messaging disabled until a separate authorized trial verifies it.

## Validate concurrent-run consent

Use a disposable project and the [Swarm runtime guide](swarm-runtime.md) for CLI setup. This check requires a desktop and an authorized human response.

1. Start one bounded run. Confirm that a separate journal is refused by default. Then request parallel approval for that journal and goal. Verify the dialog identifies both journals, the active run and the project. No is the default.
2. Choose No, then repeat and close the dialog. Confirm both requests leave the first run alone and create no second Orchestrator.
3. Request again and explicitly choose Yes. Confirm exactly one additional Orchestrator starts for the proposed goal and journal. A standing grant must not bypass this prompt.
4. While both runs are active, request a third. Confirm it is refused without starting another Orchestrator.
5. After completion, start a sequential run and confirm it needs no concurrent-run consent.

Offline tests cover mocked consent, refusal, errors and CI behavior. The native dialog still requires human validation on the target desktop. Record observations and any platform limitations privately.
