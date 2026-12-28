# E100: Trusted task resolver design

**Status: proposed design with the pure resolver implemented and verified.** `experiments/rustfall/src/task_contract.rs` now resolves only an exact model echo to a catalog-owned contract reference and fails closed on missing or mismatched candidates and unbound UIA mappings. E104 pins the catalog for read-only observation; catalog pinning for a trusted action-resolver harness and resolver runtime integration remain unimplemented. The change does not connect the catalog to the action boundary, enable a CLI action route, or send input.

## Goal

Make a frozen task contract the source of truth for a typed UI postcondition. The model may echo the condition it inferred, but cannot choose the target field or success value. Keep Orbit's action route disabled while the catalog lacks independently verified UIA bindings.

## Inputs

The resolver should receive:

- A task ID supplied by a trusted task harness before planning. The model response and free-form task text must not select or replace it.
- A fixed, versioned task catalog whose own bytes are pinned by the harness. E096 also pins the frozen E063 source bytes, but its audit CLI accepts a catalog path; a future resolver must not accept a model- or request-selected path.
- An optional model-authored `Plan.postcondition`, treated only as a candidate echo.

The resolver returns the task-owned target identity, field ID, exact initial and expected values, readback/action bindings, semantic-event cap, and freshness limit. It does not return an executable action authorization.

## Fail-closed outcomes

Return a non-executable stop for an invalid catalog/version/hash, missing or duplicate task ID, candidate mismatch, absent candidate where one is required, or unbound readback/action control. A candidate mismatch must not cause the resolver to adopt model values. With the current E096 support-09 entry, both UIA bindings are unbound, so resolution must stop before any UIA read or backend call.

With synthetic bound mappings and an exact candidate echo, the resolver returns a catalog-owned contract reference. Separately, `audit_summary` can report `bindings_complete: true`. Neither establishes live UIA identity, freshness, local review, or action-route readiness; `action_route_enabled` remains false.

## Smallest safe implementation

The code increment adds a pure `resolve_candidate(trusted_task_id, model_postcondition)` function in `experiments/rustfall/src/task_contract.rs`, operating on an already validated catalog. It:

1. Resolve the trusted ID exactly once.
2. Compare any model candidate's AutomationId, value source, and exact initial/expected values with the frozen readback binding and contract.
3. Return a typed resolution result built from catalog fields, never from candidate values.
4. Stops with the relevant unbound-binding reason before exposing any result for execution.

Catalog loading remains on the read-only audit path; the resolver is not called by `run_one_click_boundary` or any CLI. No current route supplies a trusted task ID before planning: `task-contract-audit` accepts a caller-selected catalog path and ID but no candidate, while `analyze`, `observe`, and watch routes pass free-form task text without a task ID. `run_requires_review` is unchanged, and no backend or action command was added.

The next code increment is to pin the E096 catalog bytes and add a task-scoped **read-only** planning entrypoint that receives a trusted task ID before inference. It can run planning and then call the pure resolver to check the model candidate, while storing the resolver outcome separately from the plan. Keep action authorization unchanged and validate native UIA mappings separately before considering any action admission.

## Acceptance checks

- A synthetic fully bound copy of the E096 support-09 task resolves to `orbit.synthetic.support-desk`, fixture `support-09`, record `CS-8164`, field `record.CS-8164.status`, exact `RESOLVED` initial value, exact `OPEN` expected value, one semantic event, and 1,000 ms freshness. The real E096 catalog has unbound UIA mappings and must stop with `ReadbackUnbound` before returning a contract.
- A matching model candidate resolves only to the catalog-owned values. Mismatched AutomationId, value source, initial value, or expected value is rejected. The resolver must not let a candidate choose the task field ID.
- A catalog whose precondition and postcondition field IDs differ is invalid, even if the model candidate otherwise matches.
- Invalid catalog bytes/hash/version, missing or duplicate task ID, and unknown operator fail closed.
- The current unbound E096 entry stops before UIA or backend calls.
- A fully bound synthetic catalog can report `bindings_complete: true` while `action_route_enabled` remains false.
- `run_requires_review` still blocks every non-empty action plan; no production caller is added for `run_one_click_boundary` and no input is sent.

Under `rustup run 1.95-x86_64-pc-windows-msvc`, `cargo fmt --check`, the focused resolver tests (4 passed), the full Rust test suite (107 passed), and Clippy with `--offline --locked --all-targets -- -D warnings` passed. The active GNU toolchain still lacks `dlltool.exe`; the installed MSVC toolchain was used for verification. No tests invoke UIA or input.

## Evidence and limits

- E096 task UI contract catalog (`../../../experiments/rustfall/experiment-096-2026-12-21-task-ui-contract-catalog/task-ui-contracts.json`)
- Catalog parser and audit tests (`../../../experiments/rustfall/legacy/src/task_contract.rs`)
- Dormant action boundary and review gate (`../../../experiments/rustfall/legacy/src/main.rs`)
- [Independent verifier design](../2026-12-21-orbit-independent-verifier-design/README.md)

E096 currently provides a read-only catalog audit, not runtime task resolution. Its support-09 mapping is synthetic and unbound; the separate UIA verifier still consumes model-authored candidate data. This design closes neither the live-app mapping gap nor the native action gap.

## Follow-up: E104 trusted-task observation

[E104](../2026-12-22-orbit-e104-trusted-task-observation/README.md) adds a separate `task-observe` path. It pins the fixed E096 catalog bytes, resolves the contract ID before inference, passes only trusted target/field identity to a description-only model request, withholds expected values, and always reports `action_route_enabled=false`. E104 matched one reused saved support-09 screenshot with zero proposed/executed actions. This is a visual candidate, not UIA verification or action authorization. The E100 exact candidate resolver remains unwired because E096 bindings are unbound.
