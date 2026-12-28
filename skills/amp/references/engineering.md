# Find a test that can disprove the fix

Choose verification by the uncertainty it resolves. Start with the smallest faithful reproducer, contract test, fixture, incremental compile or component preview. If the claim depends on a real service or renderer, use a bounded real probe. A mock or headless physics pass cannot establish live behavior or visual quality.

After local evidence passes, test changed integration boundaries. Batch related changes and reuse artifacts only when source, configuration and dependency identities match. Run full builds, renders, packages and end-to-end checks when the user requires them, when integration is ready, or when the claim needs that scope. Preserve required final checks even if local checks pass. Simple tasks need no extra reports or consultations.

For an optional offline decision replay, run `python -B tests/verification_loop.py`. The policy helper (`../scripts/verification_loop.py`) accepts JSON on stdin with `choose` or `summarize`. It recommends a boundary from supplied evidence and does not run checks or establish acceptance. Verify the actual final artifact independently.

For `choose`, set `evidence_fresh` only after observing the current target. Otherwise provide complete matching `cache_identity` and `current_identity` objects with source, config and dependencies. Missing identities require a local check. For example, `{"local_evidence_current":true,"evidence_fresh":true,"full_required":true}` still selects full verification.

Start with the cheapest check that can expose the defect. Use fixed inputs, a controlled clock or a sanitized, labeled replay where appropriate. Turn recurring corrections into tests or lint rules. Fix failures before expanding the run. Then inspect changed visuals and exercise the affected workflow end to end on the same build. Run the project's required checks before delivery. A replay proves only the recorded case.

Consult when a consequential choice between methods or causes survives local checks. Trace one input from producer to consumer first. Skip advice when the contract and a local reproducer settle the repair.

Luna writes one focused test for the requested change. Separately check the behavior at risk. For example, two iterators can yield identical values while consuming the first input at different times. Use a counting source and compare reads at construction and after the first yield. If the requirement is to preserve timing, match the old behavior locally. A tie on output alone is no reason to consult.

Run the focused test before relying on it. Confirm the old version fails for the intended reason and the repair passes. A preservation check may correctly pass on both. If a trusted reference fails, isolate the disputed assertion. A width limit of two and a mandatory three-dot suffix cannot both hold. Follow the controlling requirement and report the conflict. Keep speculative cases separate from required checks.

Two exports finish successfully, but the viewer still clips the last label. Before exporting again, check which file the viewer opened. If the viewer loaded an older copy, correct the publication path. If it loaded the new file, compare the label bounds with a page that renders correctly. Ruling out stale data is progress even while the label remains clipped.

When following an advisor's method, turn each recommendation into a checkable action. For a ranking problem, write down the objective order and test a feasible but inferior candidate. For a retry, identify which downstream outputs depended on the old version. When practical, use a separate implementation for verification. If one check fails, keep independent passing outputs fixed, isolate the smallest counterexample and change the failed method. Recheck the repaired output and its dependents before acceptance.

Use `amp verify artifact --request -` with independent expected_path and observed_path plus expected_sha256 for version checks. Obtain a running target's path from its process. A launcher hash proves only launcher identity.

Use `amp verify tests --request -` with runner (cargo or unittest), exit_code and complete output. Supply exact verbose names in expected_tests for named gates. Verify runner identity, intended selection and a failing control before broad execution. Missing or unsupported evidence leaves the claim open. Compare the expected build with the actual target before review and repeat after a replacement.

For named Cargo checks, isolate the intended package and target, for example `cargo test --offline -p selection --test required -- export --exact`. Set `"single_suite":true` alongside `"expected_tests":["export"]`. Verify the invocation separately. A namesake in another target can pass while this test is ignored.

State the invariant and the smallest failing input. Run a focused reproducer first. If a local syntax check, type check or failing assertion identifies the repair, fix it within scope and rerun before requesting anything.

For an unresolved case, include the relevant branch or contract, observed failure and proposed repair. Ask for one counterexample that separates a correct implementation from a plausible shortcut. For a small authorized code excerpt use --attach with a sanitized UTF-8 source file. Avoid sending the whole repository.

Check the baseline fails for the intended reason, the repair passes and a deliberately invalid variant fails. Use isolated fixtures for negative controls. Verify the test actually ran. If the test or guard changed, rerun all three under the same final guard. Report remaining uncertainty when any control is unavailable.

## Offline example

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Objective: Prevent duplicate writes while preserving eventual delivery.\nProposed approach: Compare queue-only retries with stable IDs across client and queue retries.\nUnresolved question: Which retry ownership and ID scheme prevents duplicate writes after a timeout?",
  "evidence": [
    "Client retries and queue redelivery each passed isolated timeout tests. In combination we observed two writes for one job.",
    "The client preserves a request ID across retries. Redelivery preserves the job ID but creates a new request ID. The service deduplicates by request ID.",
    "Luna proposes queue-only retries. The competing design keeps client retries and changes how IDs are assigned."
  ],
  "constraints": [
    "Preserve eventual delivery after worker restart. The service API is fixed. Use a disposable local simulation."
  ],
  "payload": {}
}
```
