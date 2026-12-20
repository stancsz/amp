# M7E · Parallel Luna orchestration

**Conditional experiment after [M7D](M7-LUNA.md).** Hold the accepted solo guidance policy constant across arms. Can one Luna High coordinator deliver more independently accepted work per hour by asking amp where to split a hard task, then assigning ready work to other Lunas?

The first deliverable is a caller policy and a reproducible evaluation. Scheduling belongs to the host. Keep the Rust CLI standalone, preserve one request per consultation and leave global hooks off. No runtime or default delegation change ships with this proposal.

## Why test this now?

In the [40-task study](research/2026-12-19-r56/README.md), a Luna retry passed 36 tasks and immediate hints passed 35. A retrospective local correction tied delayed hints at 38. Run cheap checks before spending a consultation.

In the [30-session recovery pilot](research/2026-12-20-luna-path-change/README.md), all 30 implementations passed behavior checks but only 29 met delivery criteria. The final three guarded runs all verified the prerequisite and delivered. Neither study measured parallel speedup. M7E tests whether better decisions about dependencies and proof justify coordination overhead.

## Proposed instruction for the coordinator

> Before large work, list the requested outcomes and how to prove each one. Check the riskiest shared assumption first. When the split, dependency order or acceptance test remains unclear, ask amp for the smallest decision that unlocks work.
>
> Whenever at least two substantial, independent tasks are ready and delegation is authorized, keep the critical path and spawn Luna workers for the others within capacity. Recheck after every prerequisite, discovery, worker return and integration. Continue useful work while workers run. Verify their evidence and own the integrated result.

### Decide what is ready

1. Break each outcome into tasks until one owner can produce a reviewable artifact and demonstrate a specific pass condition. Keep the original outcome IDs fixed throughout.
2. A task is ready when its inputs are verified, its scope is authorized and its writes and exclusive resources are free. Serialize edits to a shared contract or operations on one desktop. Batch tiny checks locally when handoff would cost more than execution.
3. If the split is uncertain, send one validated, sanitized question with the objective, observed constraints, completed checks and candidate boundaries. For example, “Which dependency must I verify first, which tasks can then run independently, and what observation would reject this split?” Test the answer locally. A clear next check needs no planning call.
4. Start with a pilot cap of four simultaneous workers, subject to tighter host limits. Fill available slots as work becomes ready. Only the coordinator spawns workers. Record why a ready task waited. Keep working serially when delegation is unavailable.

### Choose effort by the decision required

| Luna effort | Starting assignment | Evidence to return |
|---|---|---|
| Low | Inventory callers or run a known check | Paths, observed values or executed test count |
| Medium | Implement a bounded component or write tests against a fixed contract | Scoped changes and focused test results |
| High | Resolve conflicting requirements, integrate components or independently assess delivery | Reproducer, counterexample and verified conclusion |
| XHigh or Max | Exceptional unresolved reasoning after a narrower investigation | Failed assumption and evidence justifying extra cost |

Use a fresh, compact brief. Include outcome ID, owner, allowed files, dependencies, excluded work, pass condition and required artifact. A worker returns its changes, actual observations and unresolved risks. Reconcile an existing job before reassigning it. Increase effort only when evidence points to reasoning difficulty. Missing inputs require a prerequisite check.

## Worked example · Import a CSV without losing existing records

The coordinator verifies the duplicate-key policy against a fixture, freezes the row contract and retains integration. These tasks can now overlap.

| Task | Owner and scope | Acceptance evidence |
|---|---|---|
| A | Luna Medium, parser only | A quoted comma stays in one field and a malformed row reports its source line |
| B | Luna Medium, merge function only | A duplicate updates once and an unrelated record survives |
| C | Luna Low, read-only compatibility inventory | Each existing importer maps to a path and invocation |
| D | Luna High, independent test fixtures only | A deliberately destructive merge fails the preservation test |

As soon as A and B return, the coordinator checks their diffs and runs the combined import. D can prepare the negative control before integration. Final acceptance requires the real import to preserve unrelated records, reject malformed input without partial writes and pass the compatibility checks from C. If A changes the row contract, invalidate dependent evidence and retest affected tasks.

Track each task as waiting, ready, running, reported, accepted or blocked. Only the coordinator accepts a result after inspecting evidence. An empty test selection, stale artifact or worker assertion alone cannot pass. An inherited timeout or two same-cause failures invoke the [amp recovery gate](../skills/amp/SKILL.md) before broad execution resumes. Continue unrelated work. At delivery, ask amp once to judge each original outcome against evidence, resolve runnable gaps and verify the integrated result.

## Build and evaluate

1. **Freeze the scorer first.** Create a new dated research folder. Define user outcomes, hidden checks, time and spending limits, resource caps and failure accounting before running any arm. Include a serial task, a wide independent batch, a shared dependency that unlocks work mid-run and a misleading worker success. Prove the scorer rejects missing evidence and broken integration.
2. **Pilot the caller policy.** Record task transitions, dependencies, effort, consultation decisions and artifact references. Replay the schedule offline to detect premature starts, overlapping ownership and unjustified idle time. Keep live inference out of CI.
3. **Run matched trials.** Use fresh isolated sessions, identical starting states and equivalent hardware. Rotate order, avoid contention between arms, pin versions and blind the scorer. Keep any mandatory completion review constant across arms. Repeat on unseen projects before recommending a default.

| Arm | Policy | Comparison |
|---|---|---|
| A | Solo Luna High with local checks | Baseline |
| B | A plus targeted amp planning | Planning alone |
| C | Parallel Luna with a fixed initial split and Medium workers | Delegation alone |
| D | C plus targeted amp planning | Incremental value of amp |
| E | D plus renewed scheduling and variable effort | Combined policy |

Count fixed user outcomes once, regardless of how many subtasks Luna creates. Divide accepted outcomes by total elapsed hours across all trials, including failed attempts, waits and integration. Report complete-task acceptance, median delivery time, time to first proof, duplicate worker time, rework, idle capacity, external delays and total usage across all agents. Separate estimated USD from actual charges. Missing billing data leaves cost savings unproven.

**Proposed promotion gate.** Require E to beat both A and C on accepted outcomes per hour in two held-out rounds within the frozen budgets. Block rollout if E loses any required outcome either control delivered, leaves an integration regression or exceeds a budget. Compare D with C before crediting amp. If E improves on D, isolate scheduling and effort in separate follow-ups before attributing the gain.

Stretch targets against A are twice the throughput and 40% lower median delivery time on large tasks, with duplicate work below 10% of worker time. These are hypotheses. Publish failures and retain the existing policy if the gate fails.
