# Find a test that can disprove the fix

Consult when a consequential choice between methods or causes survives local checks. Trace one input from producer to consumer first. Skip advice when the contract and a local reproducer settle the repair.

Luna writes one focused test for the requested change. Separately check the behavior at risk. For example, two iterators can yield identical values while consuming the first input at different times. Use a counting source and compare reads at construction and after the first yield. If the requirement is to preserve timing, match the old behavior locally. A tie on output alone is no reason to consult.

Run the focused test before relying on it. Confirm the old version fails for the intended reason and the repair passes. A preservation check may correctly pass on both. If a trusted reference fails, isolate the disputed assertion. A width limit of two and a mandatory three-dot suffix cannot both hold. Follow the controlling requirement and report the conflict. Keep speculative cases separate from required checks.

When following an advisor's method, turn each recommendation into a checkable action. For a ranking problem, write down the objective order and test a feasible but inferior candidate. For a retry, identify which downstream outputs depended on the old version. When practical, use a separate implementation for verification. If one check fails, keep independent passing outputs fixed, isolate the smallest counterexample and change the failed method. Recheck the repaired output and its dependents before acceptance.

Use `amp verify artifact --request -` with independent expected_path and observed_path plus expected_sha256 for version checks. Obtain a running target's path from its process. A launcher hash proves only launcher identity.

Use `amp verify tests --request -` with runner (cargo or unittest), exit_code and complete output. Supply exact verbose names in expected_tests for named gates. Verify runner identity, intended selection and a failing control before broad execution. Missing or unsupported evidence leaves the claim open. Compare the expected build with the actual target before review and repeat after a replacement.

Smoke versus contract example: a CSV utility passing `Alice,alice@example.org` proves only that ordinary record. If the visible contract promises quoted commas, check a quoted-name record against exact output and a separate `csv.reader` reference before claiming the CSV requirement. Until then, report ordinary input as passing and quoted input as unverified.

Repeated success versus progress: rerunning an export twice exits successfully, but the saved PDF still clips the same final label and no new measurement rules out a cause. Stop repeating the export. Predict that changing the print layout will remove the clipping, then compare with a known-good page as a healthy control. A successful parent check that finds the clipping gone, a control that exposes a broken check, or evidence that rules out the layout hypothesis is new evidence; an unchanged repeat is not. Leave unresolved checks marked pending rather than treating them as failures or passes.

For named Cargo checks, isolate the intended package and target, for example `cargo test --offline -p selection --test required -- export --exact`. Set `"single_suite":true` alongside `"expected_tests":["export"]`. Verify the invocation separately. A namesake in another target can pass while this test is ignored.

State the invariant and the smallest failing input. Run a focused reproducer first. If a local syntax check, type check or failing assertion identifies the repair, fix it within scope and rerun before requesting anything.

For an unresolved case, include the relevant branch or contract, observed failure and proposed repair. Ask for one counterexample that separates a correct implementation from a plausible shortcut. For a small authorized code excerpt use --attach with a sanitized UTF-8 source file. Avoid sending the whole repository.

Check the baseline fails for the intended reason, the repair passes and a deliberately invalid variant fails. Use isolated fixtures for negative controls. Verify the test actually ran. If the test or guard changed, rerun all three under the same final guard. Report remaining uncertainty when any control is unavailable.

## Offline example

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Where should retries be owned to prevent duplicate writes? Give one failure sequence that distinguishes the designs and its expected result.",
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
