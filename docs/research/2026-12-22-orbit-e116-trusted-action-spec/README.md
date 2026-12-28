# E116: trusted action spec resolution

## Goal

Translate an exact model postcondition echo into a typed spec owned by the trusted task catalog. Preserve the catalog's action operation so future native execution cannot silently treat a UIA Invoke contract as a coordinate click.

## Change

`TaskUiContractCatalog::resolve_action_candidate` wraps the existing candidate resolver. It returns private-field task, record, field, precondition, postcondition, freshness, event-limit, control identity, control type, and operation values only after the candidate exactly matches the catalog and both readback and action controls are bound. `UiActionOperation::UiaInvoke` remains an explicit typed value. The dormant `run_one_click_boundary` now requires a pinned catalog and trusted task ID, resolves this spec before any target or verifier probe, and rejects candidates that cannot produce it. The synthetic all-bound case proceeds only to the existing stricter `LocalReviewRequired` gate.

The boundary remains dormant with its local review gate closed and has no concrete input backend. It also stops with `ActionBackendMismatch` if the resolved catalog operation requires UIA Invoke while the only backend interface accepts coordinate clicks. This change does not authorize or perform an action.

## Verification

- Synthetic all-bound catalog: exact candidate resolves to `e063-support-09-reopen`, record `CS-8164`, status field, exact initial/postcondition, 1000 ms freshness, one-event cap, `reopen-button`, Button, and `UiaInvoke`.
- Pinned E096: stops at `ReadbackUnbound` before producing an action spec.
- Pinned E107: an exact echo of the readback values stops at `ActionControlUnbound` before producing an action spec.
- Boundary E096/E107 checks: both stop as `TrustedActionUnavailable` with zero target probes, verifier calls, or clicks. The synthetic bound boundary case reaches `LocalReviewRequired` with the same zero counts.
- A synthetic `UiaInvoke` contract paired with the coordinate-click mock stops at `ActionBackendMismatch`, with zero target probes, verifier calls, or clicks.
- Windows MSVC Rustfall run: `cargo fmt --check`, Clippy with `-D warnings`, all 130 tests, and build passed using Rust 1.95 and a fresh offline `CARGO_HOME`.

Sources: resolver implementation and tests (`../../../experiments/rustfall/legacy/src/task_contract.rs`), boundary checks (`../../../experiments/rustfall/legacy/src/main.rs`), [E096 unbound synthetic contract](../../../experiments/rustfall/experiment-096-2026-12-21-task-ui-contract-catalog/README.md), and [E107 Calculator readback catalog](../../../experiments/rustfall/experiment-107-2026-12-22-calc102-readback-catalog/README.md). Focused tests: `task_contract::tests::action_resolver_returns_catalog_owned_values_and_typed_uia_operation`, `task_contract::tests::pinned_catalogs_reject_unbound_action_specs_before_resolution`, `tests::native_one_click_boundary_rejects_unbound_catalogs_before_any_probe`, `tests::native_one_click_boundary_keeps_stricter_review_gate_closed`, and `tests::native_one_click_boundary_rejects_uia_invoke_for_coordinate_backend`.

## Limits and next step

This proves contract resolution and fail-closed boundary ordering only. It does not supply a live UIA element, prove process creation identity, carry task/run/reset provenance in readback evidence, or verify a post-action change. [E118](../2026-12-22-orbit-e118-action-intent-binding/README.md) now binds an untrusted model intent to the catalog's exact UIA Invoke control, but still stops at local review. The next implementation must add process/run-bound fresh precondition evidence before any future backend branch. Keep E096/E107 unbound catalogs and the production action route closed until the corresponding readback, control identity, and independent postcondition evidence exist.
