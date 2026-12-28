# Swarm deterministic baseline

Captured 2026-12-28 on Windows using Rust 1.95.0 MSVC and Python.

## Reproduce

```powershell
cargo +1.95.0-x86_64-pc-windows-msvc build --offline --locked --example swarm_sim_state
python -B tests/swarm_simulator.py
```

Use the installed native toolchain on other hosts. The simulator runs its
entire suite twice and asserts byte-identical serialized traces. Source and
output fingerprints use LF-normalized text and are in [sha256.json](sha256.json). Full observed output is
in [simulation.json](simulation.json).

## Results

- 26 paired cases, 12 recoverable.
- Unnecessary stops, legacy 0, current 0. Relative reduction is undefined
  because the baseline is zero.
- Modeled human interventions, legacy 4, current 4.
- Deadline misses, legacy 1, current 1.
  The virtual deadline is 120 seconds.
- The separate current-only coordination trace checks peer and manager
  acknowledgments, dependency readiness, revision fencing, independent progress
  and resumption after revised input.
- The evidence-boundary control shows that Rust accepts a caller's unverified
  claim. Host verification remains necessary.

## Limits

The archived Mission is exercised with a modeled host and independent policy
adapters. The current adapter exercises Rust domain transitions and views with
virtual time and mirrors the journal's agent-expiry fence. It does not run the
real host, journal storage or live agents. Ownership, identity, delivery
readback, and human intervention are modeled. The legacy transport and takeover
are not executed. Revision fencing does not establish binary identity.
The results do not estimate live stop probabilities or demonstrate a 90%
reduction. No live inference or dispatch was used.

## Deterministic gap matrix

The named tests are in this checkout. Run the Rust suite with
`cargo test --offline --locked` and the simulator as shown above.

| Area | Existing executable evidence | Remaining boundary |
| --- | --- | --- |
| Replay and corruption | `src/swarm/storage.rs::restart_dedup_recovery_and_corruption` reopens the journal, removes incomplete pending data, checks request conflicts and rejects corruption. `tests/swarm.rs::checkout_handoff_restart_and_stale_review` reopens via separate CLI processes. | No power-loss or filesystem durability test. |
| Concurrent writers | `src/swarm/storage.rs::concurrent_sequence_claims_are_serialized` races two threads against the same expected sequence and checks one winner. | Separate-process contention and network filesystems are not covered by that race. |
| Time boundaries | `src/swarm/storage.rs::expired_management_runs_are_fenced_at_write_time` and `worker_lease_requires_manager_after_expiry` test expiry, fencing and renewal with supplied timestamps. `src/swarm/views.rs::adaptive_checks_respect_new_blockers_and_expiry` tests heartbeat timing. | Real host liveness and clock skew are unverified. The simulator mirrors the agent fence rather than opening storage. |
| Message idempotency | `tests/swarm.rs::outage_handoff_reconciles_without_duplicate_delivery` checks transitions and duplicate acknowledgment. `restart_reconciles_host_receipt_without_resending` reopens the journal around a modeled host receipt and retries identical request IDs. | A local receipt file models host delivery. Distinct IDs with identical text are not semantic duplicates. Real host readback is unverified. |
| Ownership | `src/swarm/storage.rs::worker_lease_requires_manager_after_expiry` rejects expired worker writes; the simulator's ownership-live/unknown cases hold without dispatch. | The host inventory and exclusive live ownership are modeled. Lease expiry alone cannot establish that a host turn stopped. |
| Reviews and evidence | `tests/swarm.rs::checkout_handoff_restart_and_stale_review` rejects stale and self reviews. Simulator evidence_boundary shows that Rust accepts caller claims without checking a host artifact. | Binary identity and actual acceptance commands require host verification. |
| Continued work | Simulator coordination checks peer/manager acknowledgment, dependency readiness, independent progress and revised task execution against Rust state. | No live agents, scheduler or external message transport are exercised. |

The release also tests nested team ownership and routing, legacy revisioned
journal replay, projection failures after a committed write, and task
progress independent of worker liveness. These are covered by the Rust tests
`recursive_teams_preserve_home_identity_and_route_results`,
`replay_legacy_revisioned_budget_and_approval_events`,
`committed_write_reports_registry_failure_and_rebuilds`, and
`worker_liveness_does_not_hide_stale_task_progress`.
