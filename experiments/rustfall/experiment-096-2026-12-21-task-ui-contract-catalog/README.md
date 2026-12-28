# Experiment096: source-pinned task UI contract catalog

## Question

Can Orbit load a strict task contract from a versioned catalog and prove the
catalog still refers to the frozen E063 source, without treating an unbound
synthetic control as executable?

## Method

Added `task-ui-contracts.json` for E063 `support-09` / `CS-8164`, with an exact
`RESOLVED` to `OPEN` transition, one-event limit, and 1,000 ms freshness bound.
The catalog pins the source path and SHA-256. Its UIA readback mapping and
action control are both explicitly unbound because the existing E094 mapping
is test-only and E075 supplies no production control identity. The preserved
E063 fixture creates its status span without an explicit DOM `id` and changes
it through Playwright, so its saved evidence does not establish a UIA
AutomationId.

Orbit now has a strict serde loader that rejects unknown fields, invalid schema
values, duplicate task IDs, unsafe paths, out-of-project paths, and a changed
source hash. The fixed trusted loader verifies the compiled catalog digest and
parses the same byte buffer, so its parsed catalog cannot diverge through a
second file read. `task-contract-audit` reports the resolved target and contract
limits. The report exposes `bindings_complete` when both readback and
action-control bindings are supported and bound, and separately reports
`action_route_enabled=false`. Complete catalog metadata does not mean the
runtime action path is enabled. This command audits metadata only; it does not
connect a task contract to the action boundary or send input.

The pinned catalog wrapper exposes a `catalog_readback_spec` helper covered by
unit tests. It accepts only a task ID and returns catalog-owned UIA identity
and exact values; it does not accept model-authored fields or require
action-control binding. The actual E096 task still returns `ReadbackUnbound`.
The helper has no UIA caller and does not establish a live UIA read or
transition verification.

## Results

- The catalog loaded and reported `readback_binding=unbound`,
  `action_control=unbound`, `bindings_complete=false`, and
  `action_route_enabled=false`.
- A synthetic fully bound catalog reports `bindings_complete=true` while
  `action_route_enabled` remains false.
- An unknown task ID exited 2 with `MissingTask`.
- Offline tests reject changed source hashes, unsupported schema versions,
  unknown operators/fields, and out-of-root catalog paths.
- The fixed loader rejects changed catalog bytes and tests that parsed task
  identity comes from the exact supplied bytes whose digest was checked.
- The existing native one-click review gate remains closed. No app, provider,
  Skydive, or Freefall interaction occurred.

Windows worker checks used Rust 1.95 MSVC with offline locked dependencies:
`cargo fmt --check`, 114/114 tests, Clippy all-targets with warnings denied,
and build all passed.

## Limits and next step

This is production-shaped catalog loading and read-only audit, not production
task authorization. E096 does not bind a trusted UIA readback or action
control, invoke UIA, or verify a live transition. E104 later adds a trusted-task
visual observation consumer that pins the catalog bytes and resolves the task
ID before inference, but does not call `catalog_readback_spec` or UIA. The
support-09 readback/action mappings remain unbound, so E104 does not close the
live-app mapping gap or enable native actions. Keep action execution blocked
until a trusted control mapping and reviewed authorization exist.

The Skydive live preflight was skipped at the user's direction, and Freefall
is unavailable. No comparative benchmark claim is made.

