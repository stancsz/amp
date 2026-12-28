# Reliable, simpler AMP Swarm

> Offline validation plan only. No live launches, dispatch, installation or publication.

# Goal

Make Swarm reliable with less Rust and less coordination overhead. Preserve ownership, permission boundaries and honest delivery evidence. Validate entirely offline.

# In scope

- Simplify storage and derived views after compatibility checks.

- Reduce duplicate dispatch and recovery guidance.

- Verify failure cases and measure task outcomes.

# Proposed approach

1. Freeze baseline and inventory SQLite consumers.

2. Simplify the store if compatibility checks permit.

3. Simplify dispatch and unify status rules while preserving uncertain delivery.

4. Fix skill installation parity and shorten entrypoints.

5. Run deterministic checks and compare offline results. Stop at the offline handoff.

The disposable direct-view prototype passed 17 Swarm tests. The baseline simulator reported 0→0 unnecessary stops, 4→4 interventions and 1→1 deadline misses. Live host gains remain unverified. [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html) and [Rust file synchronization](https://doc.rust-lang.org/std/fs/struct.File.html#method.sync_all) describe different durability mechanisms.

# Decisions

- Offline validation only. No live launches, dispatch, installation or publication in this plan.

# Implementation and acceptance

## 1. Establish the baseline

Record the source revision and dirty work separately from the installed release. Inventory supported SQLite readers in the repository, installer and documented interfaces. Record unknown external consumers as a compatibility risk. Capture output schemas and timing for small and large synthetic journals.

## 2. Simplify the store

Replace the derived SQLite org and leases projection with views over replayed Rust state if the compatibility inventory permits. Retain the JSON journal, checksums, locks, request deduplication and revision fences. If supported readers require the database, preserve it until a migration is agreed. Do not rewrite existing journals.

Verify old journal replay, corrupt entries, interrupted writes, conflicting requests, concurrent processes and read-only commands. Compare output and latency against baseline. Investigate any regression before removal.

## 3. Tighten coordination

Use one accountable owner and stable dispatch ID per task revision. Keep intent, observed delivery and acknowledgment distinct. On uncertain delivery, hold and reconcile. Never resend solely on a timeout or lease expiry. Derive status and attention from the same task rules. Consolidate duplicated transitions only where guarantees hold.

Test competing senders, lost acknowledgment, stale revisions, active workers with stalled tasks, user stops and expired grants. Include healthy controls and verify that a linked acknowledgment is required for completion.

## 4. Simplify the guides

Keep the amp-swarm entrypoint short and link to the primary Swarm guide. Repair the stale runtime reference and test clean installation, upgrade and customized entrypoints in temporary homes. Keep Watch optional with separate consent and a self-contained heartbeat. Review word budgets as soft prompts, preserving essential recovery and permission rules.

## 5. Verify and hand off

Run the project’s Windows offline checks and simulator against both versions. Compare task completion, duplicate dispatches, false completion, modeled interventions, recovery time and context cost. Require no regression in safety cases. Report platform and host behavior that remains unverified. Keep changes isolated and reversible. Finish with an evidence report and independent QA.
