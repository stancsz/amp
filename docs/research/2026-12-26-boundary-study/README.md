# Boundary study v1 · preregistration draft

Design and offline record checks only. No candidates screened, models called, costs measured or live harness approved. Freeze and sign the protocol and budget before screening. This enriched sample cannot estimate ordinary workload performance.

## Population and selection

Collect independent real tasks across repository regressions, multi-file changes, ambiguous planning, tool failures, QA decisions and long-horizon handoffs. Require an immutable snapshot, task statement, pinned executable hidden oracle or blinded rubric, and independently verified good and bad controls. Exclude leaked solutions, duplicate patches, trivial formatting, ambiguous acceptance and unavailable environments. Keep development, pilot and confirmation disjoint by underlying issue and repository family where possible. Hash snapshots and record provenance privately.

Freeze model, harness, tools, environment, skill and oracle versions before screening. Screen with solo Luna only, initial attempt plus two retries, in two fresh contexts. Stop on acceptance. Both repetitions must classify identically. First-pass successes are excluded from both scored cohorts. Hard means all three fail in both runs. Retry means the first fails and a later attempt passes in both runs. Unstable, blocked and invalid cases are quarantined. Record all exclusions and screening distributions. Select 5 hard and 5 retry for a disjoint pilot, and 100 each for confirmation. Sample eligible cases using a frozen seeded shuffle within family, balancing families where possible. Collect new candidates if short. Never select using AMP outcomes or change thresholds after screening.

## Paired evaluation

Compare solo Luna with Luna + AMP, including sparing Astra advice only in the latter. No standalone Astra screening, calibration, scoring or evaluation. One run per task per arm, with fresh isolated workspaces and contexts, randomized arm order and blinded grading. Match tools, three attempts and wall limits. Stop at first acceptance. Keep screening separate. The comparison measures the whole assisted workflow and cannot isolate advice from AMP routing.

Proposed caps for approval before screening: 15 minutes per attempt, 45 minutes per task arm, 60,000 Luna tokens per task arm, at most two advisor calls and 8,000 Astra tokens per assisted task. Total advisor ceiling 1,680,000 tokens for 210 pilot and confirmatory tasks, including failed calls. Screening has a separate budget requiring approval. Reserve worst-case tokens before dispatch and reconcile actual usage. Unknown usage, identity mismatch or exhausted budgets halt dispatch. Prices, tool cost rates and overall Luna budget require approval before live use.

## Outcomes and analysis

The task is the unit. Primary hard outcome is paired accepted-rate difference, AMP minus solo. Report rescue among solo failures, regressions among solo successes and false success against the independent oracle. Primary retry outcome is cost per accepted task including failed attempts, with paired successful-case cost and wall time as secondary outcomes. Report acceptance rates, attempts, retries, tool calls, timeouts, token usage and adviser share. Report all assigned cases and separately valid pairs. Missing cost is unknown and prevents a cost claim. Record family breakdown and raw paired outcomes.

Use a seeded task-paired bootstrap with 2,000 resamples for 95% intervals. Predeclare hard gain of at least 10 percentage points with lower interval bound above zero. For efficiency require at least 15% lower cost per accepted task with upper cost-ratio bound below 1 and lower acceptance-difference bound above -5 percentage points. Resample pairs for ratios, report undefined replicates and mark inconclusive if denominator is zero or evidence incomplete. Treat these as separate claims and report all outcomes, including inconclusive results. Do not tune on confirmation or claim Astra parity.

## Reliability gates

First exercise a deterministic host controller with scripted providers, zero paid tokens. Test known-good, wrong and missing artifacts, attempt cap, exact and exceeded budget, missing usage, timeout, malformed responses, crash before dispatch and after acceptance, persisted artifact recovery, replay and isolation. Require exact dispatch and receipt counts. Never retry an unknown paid dispatch without reconciliation. State must distinguish queued, running, accepted, rejected, budget exhausted, blocked and interrupted.

Then run the approved disjoint 10-task pilot, both arms, with one deliberate interruption and known-wrong control. Require all 20 terminal outcomes, no duplicate calls, false successes or silent omissions, enforced caps and reproducible grading. Any critical failure blocks confirmation until repaired and a fresh pilot passes. Pilot is a reliability check, not an effect estimate. Freeze confirmation before evaluating either arm. Archive replays separately.

## Offline implementation and limits

Run `python -B -m unittest discover -s experiments/boundary -v`. Validate a local record with `python -B experiments/boundary/study.py path/to/record.json --mode pilot` or `--mode confirm`. Records reference local SHA-256-bound blobs relative to the record directory. The validator checks screening classifications, controls, unique evidence, freeze binding, paired arms, quotas and metering. Receipt bindings include task and snapshot identity, plus screen repetition, control role or evaluation arm and run identity. Swapping evidence between tasks sharing an oracle is rejected. Tests construct synthetic records only. See the test fixture for the record format.

The validator checks recorded oracle receipts, not the authenticity of a grader or live provider. The freeze hash is a consistency check and needs an independently retained pre-run copy to establish timing. It does not dispatch, enforce live resource reservations, execute hidden oracles, verify provider identity or provide crash recovery. Those host controls and the complete real task manifest remain unimplemented and unverified. No live release gate has passed.


## Scripted execution

`harness.run(root, task, arm, provider, oracle)` executes one offline task arm.
The injected provider receives the attempt number and remaining token budget and returns
artifact bytes and integer usage. The independent oracle accepts bytes. Run both arms
with the same task and separate provider scripts. `replay(directory, oracle)` verifies
saved artifact hashes, verdicts and usage without dispatch. Unknown dispatches and
invalid usage quarantine the arm on resume. See test_harness.py for examples.

This is a single-process scripted preflight, with no network provider, real timeout
enforcement, concurrent locking, advisor reservations or external receipt reconciliation.
A process interruption after dispatch requires manual quarantine. It cannot release
a live pilot. The offline tests exercise faults and replay using synthetic artifacts.

The standalone `AdvisorBudget` guard demonstrates offline reservation, call limits,
solo denial and quarantine on unknown usage. It is not connected to a live advisor
or persisted across process restarts. Missing artifacts and malformed responses
quarantine the run. Empty byte artifacts remain valid evidence for independent grading
and must be present during replay.
