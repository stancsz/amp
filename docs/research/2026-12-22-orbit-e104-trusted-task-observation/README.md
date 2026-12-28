# E104: trusted-task saved-screen observation

**Scored once.** E104 used the new `orbit task-observe` command on the historical E076 support-09 initial PNG. The command accepts the trusted task contract ID separately from free-form text, loads a fixed byte-pinned E096 catalog before inference, and deliberately withholds the contract's expected state values from the model prompt to avoid answer leakage.

The output is description-only. Proposed actions are suppressed, and the report must keep `action_route_enabled=false`. The E096 contract's UIA readback and action-control bindings remain unbound, so this experiment can check a visual summary only. The source image is reused historical synthetic evidence, not a fresh holdout.

The unknown-task check failed closed before model inference. Two invocations also failed before inference and produced no provider call: the first passed the experiment ID instead of the catalog contract ID (`MissingTask`); the second PowerShell invocation expanded the executable path incorrectly. Both are preserved under `runs/`. The CLI usage now distinguishes `TASK_CONTRACT_ID`.

The single local Ollama inference completed in 5,261 ms. `plan.summary` exactly matched `[ {"record_id":"CS-8164","status":"RESOLVED"} ]`; proposed actions, cautions, and executed actions were zero. Output reports the trusted E096 task/target, readback and action-control bindings unbound, and `action_route_enabled=false`. The expected value was not included in the model-facing context. No live app, UIA, desktop input, or action backend was used. The binary, catalog, task, oracle, and input hashes matched the frozen pins. This is a visual candidate on a reused synthetic screenshot, not a fresh holdout or independent UIA verification.

The command uses direct local Ollama inference and emits no Amp receipt. Its exact scored binary is preserved at `runs/orbit-e104-scored.exe` (`runs/orbit-e104-scored.exe`). The offline audit checks the preserved binary rather than a subsequently rebuilt `target/debug/orbit.exe`.

## Post-run hardening

After E104, the read-only command was tightened to drop any model-authored postcondition candidate before returning the plan, and a unit test covers that suppression. This hardening has not been exercised by another provider call; the E104 score above remains pinned to its earlier binary and is not retroactively attributed to the change.

See the frozen protocol (`frozen-protocol.json`), task (`task.json`), and oracle (`oracle.json`).

