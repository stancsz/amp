# E108: pinned CALC-102 task verification

## Result

Orbit's `task-verify` command resolved the fixed, hash-pinned CALC-102 readback
contract and verified the exact current Calculator Name `Display is 102` on
one unique `CalculatorResults` element. The original command is in
`runs/task-verify.json` (`runs/task-verify.json`). The current revalidation is
in `runs/task-verify-current.json` (`runs/task-verify-current.json`); it records
the exact binary and source hashes captured before the run. The current source
checks the unique element PID and AutomationId before and after reading, and
rechecks the title, HWND owner, and UIA root.

The pinned E096 support-09 contract remains unbound. Running `task-verify`
with its ID exited 2 with `ReadbackUnbound` before calling UIA. The action
control remains unbound and `action_route_enabled` remains false. The E096,
wrong-owner, and unknown-task errors were captured; pre-UIA behavior is
supported by source control flow, not an instrumented UIA-call counter.

## Limits

E108 verifies the initial CALC-102 display only. It made no provider call and
sent no input; the Clear action and final `Display is 0` state remain untested.
The Calculator window was already open, so E108 makes no new-process claim.
This does not establish saved/live parity or bounded action execution.
