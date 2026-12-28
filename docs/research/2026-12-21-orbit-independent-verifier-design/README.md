# Orbit independent verifier design proposal

**Status: synthetic contract tests plus an untrusted candidate field and a separate read-only UIA CLI.** E074 tests exact harness-owned postcondition comparison. E075 loads the frozen E063 support-09 case through a versioned sidecar, constructs full initial/expected state maps, and requires one CS-8164 status event plus exact final-state equality. E092 adds `Plan.postcondition`, sourced from `ModelPlan`, with shape validation only; it is proposal data, not the authoritative success condition. E090/E091 add and live-check a separate read-only `uia-verify` command. No frozen task-owned postcondition is wired to that UIA reader, no native input backend exists, and every non-empty action still fails the local review gate.

## Why this is the next prerequisite

The dormant `IndependentVerifier` receives a typed candidate property/value condition plus a selected target and returns `Verified`, `Mismatch`, or `Unavailable`. E092 carries that candidate through `Plan`, but it is model-authored and only structurally validated. The checker does not prove the condition matches the user task, is a post-state, or names the task-owned field. The separate `uia-verify` CLI checks exact UIA state but is not connected to a frozen task contract or action route. A task-owned condition must remain authoritative before an action route is considered.

## Minimal postcondition contract

Use a small, exact, versioned specification frozen by the task harness before the planner runs. The planner may propose an action but must not choose or rewrite the success condition.

```json
{
  "schema_version": 1,
  "target": { "app_id": "orbit.synthetic.case-board", "fixture_id": "support-09" },
  "field_id": "case.CS-8164.status",
  "operator": "equals_exact",
  "expected": "OPEN"
}
```

For the first synthetic fixture, support a stable target/fixture ID, a declared field ID, exact string equality, and harness-owned expected values. Reject unknown schema versions, fields, operators, empty identifiers, and empty values. The E075 sidecar pins E063's frozen catalog and derives initial and expected full states from the selected case. Do not accept model-authored success predicates.

The fixture case definition owns the expected value and is loaded independently from the model plan. Example: the harness freezes the initial state `RESOLVED` and expected postcondition `OPEN`; a model response cannot make `RESOLVED` count as success by changing the expectation.

## Oracle interface

The proposed runtime oracle is read-only and separate from the planner and action backend:

```rust
trait PostconditionOracle {
    fn read_field(
        &self,
        target: &TargetIdentity,
        field_id: &str,
        not_before: Instant,
    ) -> Result<ObservedField, OracleReadError>;
}

struct ObservedField {
    target: TargetIdentity,
    field_id: String,
    value: String,
    observed_at: Instant,
    source: ObservationSource,
}
```

`TargetIdentity` must include fixture/app identity and a resolved window binding. The verifier compares the returned target and field with the frozen spec, requires a fresh observation after the action attempt, and compares the value exactly. A runtime adapter must establish its own monotonic `not_before` time; test code can inject fixed `Instant` values. Preserve wall-clock timestamps separately for audit. The result should retain the observed value, source and time. A caller-supplied boolean, model text, screenshot-only change, or scripted `Verified` flag is not oracle evidence.

The current E074 oracle reads a deterministic in-memory fixture field. E075 hashes the included frozen support-09 catalog bytes against both declarations, then checks the case's full before/after maps, one transition event, run/reset identity, sequence and freshness. This validates that synthetic harness contract only. It does **not** demonstrate Windows app readback or that an input action produced the event. Any real-app oracle needs an independently implemented read path (for example, a validated accessibility adapter) and target-binding checks.

## Required outcomes and tests

A verifier result is `Verified` only when target identity and field match, observation is fresh and post-attempt, and the exact observed value equals the frozen expected value. Otherwise return a typed stop reason with evidence where available.

| Case | Oracle response | Expected result | Action backend expectation |
| --- | --- | --- | --- |
| Exact postcondition | Correct target/field, fresh `OPEN` | Verified | No action in verifier-only tests |
| Wrong value | Correct target/field, fresh `RESOLVED` | Mismatch | No action in verifier-only tests |
| Wrong target or field | Fresh value from another fixture/window/field | TargetMismatch or FieldMismatch | No action |
| Oracle unavailable | Read error or unsupported field | Unavailable | No action |
| Stale or pre-action sample | Correct value with invalid timestamp/order | StaleObservation | No action |
| Invalid spec | Unknown schema/operator or missing identifiers | InvalidSpec before oracle read | No action |
| Collateral state changed | Target transition is correct, another frozen record differs | StateMismatch | No action |
| Missing, extra or wrong event | Event count, target or sequence violates frozen case | EventCountMismatch, SequenceMismatch or WrongEvent | No action |

Add call counters to prove invalid specs do not query the oracle. Keep verifier tests separate from backend tests; a later composed-boundary test should assert that failed preflight or failed target validation produces zero click calls, and that a successful click is followed by a fresh independent read.

## Future bounded-sequence contract (proposed, unrun)

The user's requested three-action/60-second ceiling is a future limit, not current Orbit capability. E073–E075 cover a blocked one-click boundary and one synthetic state transition; they do not authorize a second or third step. The simulator's existing `max_steps=3` and `timeout_ms=60_000` values bound recording-only simulated plan steps; they do not count semantic input events or enforce prompt-to-independent-verification timing. Its CLI timer starts after image loading and plan/input parsing, not at the task prompt. A future policy may set `max_semantic_input_events=3` (one click, shortcut/chord, or text-entry batch each counts as one event) and `max_elapsed_ms=60_000`, measured from task prompt to independently verified final state. Freeze the resolved target binding and a harness-owned precondition/postcondition for every step. Check each precondition before dispatch; after each single action attempt, require fresh independent readback and exact expected sequence/event advancement before considering the next step. Stop on mismatch, unavailable or stale readback, unexpected state, target change, or budget exhaustion; retries or replanning must not silently repeat an action. Record each step, state evidence, and stop reason. E075's one-event synthetic contract does not satisfy this sequence policy.

Test the evaluator as a pure decision layer before any runtime wiring. Unknown/disabled routes, missing opt-in, invalid target binding, missing independent verifier, unsupported action kinds, and over-cap sequences must deny. A future enabled test fixture may return only a bounded-policy candidate decision; this is not runtime authorization and sends no input. Current Orbit runtime must continue denying every non-empty action plan through the existing candidate and local-review gates, preserving `executed_actions: 0` until separate implementation and sequence-level holdout evidence is approved.

## Blockers and boundary

- `Plan.postcondition` exists as an untrusted model proposal; no task-owned authoritative postcondition is carried through runtime planning.
- E075 binds one E063 synthetic case; it does not generalize the sidecar or state oracle across the full catalog or real applications.
- A separate Windows UIA verifier and HWND/root/element PID binding passed one Calculator Name-property live check (E090/E091), but no UIA adapter reads a frozen task-owned contract or proves task-to-field semantics.
- No verifier proves that an actual native input produced the expected UI transition.
- No Win32 input backend or production action call site exists.
- Candidate postcondition shape checks reject malformed input but cannot authorize the model-authored expected value.
- `run_requires_review(plan, false)` still blocks every non-empty action plan.
- E070 replay evidence is finite synthetic gate evidence; it does not authorize live input.

Keep Orbit observe-only by default and all action paths blocked. Next, generalize versioned pre/postcondition manifests across synthetic cases and build separate read-only oracle adapters for each real app. Run fresh adversarial safety holdouts and validate HWND/PID binding before considering any backend integration.

## Evidence

- [E073 mock-only one-click boundary audit](../../../experiments/rustfall/experiment-073-2026-12-21-one-click-boundary-audit/README.md)
- [E074 test-only postcondition comparison](../../../experiments/rustfall/experiment-074-2026-12-21-synthetic-postcondition-contract/README.md)
- [E075 frozen support-09 transition contract](../../../experiments/rustfall/experiment-075-2026-12-21-frozen-support-transition/README.md)
- [Orbit route benchmark protocol](../2026-12-21-orbit-route-benchmark-protocol/README.md)



## E094 test-only binding result

E094 adds a pure resolver test: an explicit frozen task-owned contract controls the target property and exact expected value; a model plan may only echo a matching proposal. The synthetic verifier also rejects a baseline that does not match the frozen initial field value before oracle access, and the contract cannot use the same initial and expected value. These helpers remain under cfg(test) and are not called by the production action boundary. The support-09 test AutomationId is a synthetic fixture mapping, not live UIA evidence. Production contract loading, task registration, per-step baseline acquisition, the native input backend, and any admitted end-to-end action path remain unimplemented. Keep the runtime gate closed.

## E095 verifier precondition result

The production read-only UIA verifier now distinguishes the exact initial value from the exact expected value: its availability check requires the initial value, and its post-action check requires the expected value. The typed candidate rejects empty/equal values, and the model prompt describes initial/expected values. This verifier still consumes model-authored candidate data because no production task-owned contract is wired. It also has no post-action sequence/run freshness evidence, no Invoke backend, and no admitted action caller. E095 ran offline checks only; it did not repeat E090/E091 live UIA reads or send input.
