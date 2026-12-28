# Experiment 107: pinned CALC-102 readback contract

This separate catalog binds only CALC-102's initial display readback, using
E105's recorded `CalculatorResults` / `name` / `Display is 102` evidence. Its
source path and SHA-256 pin are in `task-ui-contracts.json`; the catalog bytes
also have a compile-time hash in Orbit's fixed loader.

The action control is explicitly unbound in this historical readback-only
catalog. `Display is 0` is retained as the card's proposed postcondition only;
E105 did not inspect or bind the Clear control. E121 later records two matching
read-only scans and pins a separate CALC-102 action catalog for `clearButton`.
`task-verify` remains read-only and always reports `action_route_enabled=false`.

E096 support-09 remains in its original catalog and remains readback-unbound.
An offline unit test combines pinned CALC-102 catalog and candidate resolution,
then confirms the resolver returns `ActionControlUnbound`. The test itself
makes no UIA or action-backend call.
