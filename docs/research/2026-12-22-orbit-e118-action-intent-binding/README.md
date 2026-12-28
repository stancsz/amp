# E118: typed UIA Invoke intent binding

## Goal

Check that a model can express one semantic UI Automation invoke candidate, while Orbit still treats the pinned task catalog as the authority for control identity and operation.

## Change

`ModelPlan` accepts an optional tagged `action_intent` with the shape `{"kind":"uia_invoke","control_id":"…"}`. The intent is untrusted candidate data. It must be paired with a typed postcondition and cannot be combined with coordinate actions. Unknown kinds or fields, blank IDs, missing postconditions, and mixed coordinate/semantic proposals fail closed. Older plans without the field remain valid; `Plan` omits an absent intent during serialization.

The generic candidate gate reports that a semantic proposal requires catalog binding. The dormant boundary resolves the candidate through the pinned catalog, requires an exact control match, and checks the stricter local review gate before backend capability or target/verifier probes. A matching synthetic intent stops at `LocalReviewRequired`; a mismatched ID stops at `ActionIntentMismatch`; a missing intent stops at `ActionIntentUnavailable`. All tested stops have zero target probes, verifier calls, and clicks. Description-only mode removes the intent and its postcondition, and its proposal counters include non-null semantic intents.

## Verification

- Typed intent round-trip and proposal count passed.
- Unknown/malformed, blank, missing-postcondition, and mixed-action requests reject.
- Description-only suppression clears semantic intent and postcondition.
- Boundary tests cover exact/mismatched/missing intent and the existing unbound E096/E107 stops.
- Rustfall Windows MSVC offline verification: format check passed, Clippy with `-D warnings` passed, all 143 tests passed, and build passed using Rust 1.95 and a fresh temporary `CARGO_HOME`.
- Root Windows MSVC verification: format check, Clippy, and all 9 tests passed. `python tests/archive.py` passed (53 records); `git diff --check` found no whitespace errors (only existing CRLF conversion notices).

Implementation: model plan and boundary (`../../../experiments/rustfall/legacy/src/main.rs`), catalog-resolved action spec (`../../../experiments/rustfall/legacy/src/task_contract.rs`).

## Limits and next step

This is parser and dormant-boundary evidence, not native action execution. No production caller, UIA Invoke backend, current live control mapping, process-instance proof, or independent post-action verifier is added. The matching case still stops at review, and no desktop input occurs. Next, bind fresh readback to task/run/reset and process-instance identity, then recheck freshness before any future backend probe. Keep the action gate closed until real app control and postcondition evidence exists.
