# AMP Swarm design audit

## Recommendation

Keep the durable journal and explicit ownership checks. Pilot removing the SQLite projection, subject to a consumer and migration check. Reduce the separate skill entrypoint to a link and a short scope reminder. Keep host coordination in the Swarm guide and recurring observation in Watch.

## Evidence and limits

- Orchestrator coordinates attributed reports. Improver and Dogfooder have exchanged actionable reproductions and fixes. QA repeatedly verifies releases. The threads also report repeated blocked routing, uncertain receipts and expired leases. These are reports of actual coordination, not a measured productivity gain.
- Installed amp-swarm/SKILL.md referenced a missing amp/scripts/swarm_runtime.py. The installed amp Swarm guide matched the reported PR #51 hash. The sibling entrypoint was stale. Improver owns an isolated installer fix.
- In the disposable e8ce786 snapshot, direct state-derived org and leases replaced the SQLite projection. The worker removed rusqlite and replaced the projection-specific test. Independent Windows MSVC cargo test --offline --locked --test swarm passed 17/17. The worker reports full offline tests passed in the copy. Debug executable sizes were 10,592,256 and 8,640,000 bytes. These are debug sizes, not release measurements.
- The prototype retains journal replay, request deduplication, sequence fencing, ownership and uncertain-delivery transitions. It removes the SQLite file and its refresh failure behavior. External SQLite readers, migration, large-journal performance and actual host dispatch remain unverified.
- The dirty working checkout differs from the release snapshot. On Windows MSVC 1.95, cargo fmt --check, cargo clippy --offline --locked --all-targets -- -D warnings, cargo test --offline --locked and python tests/archive.py passed in the checkout. The checkout's Swarm integration suite ran 6 tests. This does not verify Linux or the installed host.

## Keep

- Append-only, checksummed journal, locking and replay, stable request IDs and conditional writes.
- Current task revision, one accountable owner, grant and stop enforcement, expiry fencing and independent review.
- Honest intent, delivery and acknowledgment states. A successful local write cannot guarantee host delivery. A lease expiry cannot prove a host stopped.
- Derived status and attention views. Keep host permissions and actual artifact verification outside the CLI.

## Simplify in order

1. Fix alias installation and upgrade parity. Keep a small amp-swarm entrypoint that loads amp and its Swarm guide. Remove references to the absent runtime. Test fresh install, old alias migration and customized aliases.
2. Check SQLite consumers before removing the projection. If none are supported, use direct state views and test old journal replay, concurrent writes, read-only behavior and recovery. If consumers exist, retain compatibility or explicitly migrate them. Compare large-journal timings.
3. Review domain transitions against observed scenarios. Consolidate repeated validation only where behavior and error semantics remain stable. Avoid adding a second scheduler or automatic host dispatch to Rust.
4. Keep Watch opt-in and separately scoped. Move shared policy into a single guide where possible, while keeping the scheduled heartbeat self-contained. Pilot soft word review triggers and measure task success and context cost.

## Proposed entrypoint

Treat dollar-amp-swarm as dollar-amp swarm. Load AMP and follow its Swarm guide. Keep simple tasks local. For extended work, check the current grant and host permissions before launch or resume. Reuse healthy workers, honor stops and expiry, and reconcile uncertain delivery before retrying. Use Watch only under separate authorization.

## Acceptance and stopping point

Compare matched handoff, stale revision, lost acknowledgment, restart and stop scenarios. Record completed outcomes, interventions, duplicate dispatches, false completion, recovery time and context cost. Keep the smaller design only if reliability holds. Require a separately authorized live host pilot to claim live gains. Stop simplifying when remaining rules protect a demonstrated boundary or removal lacks evidence.

## Evidence

- docs/research/2026-12-28-swarm-baseline/README.md
- docs/research/2026-12-28-swarm-observer/README.md
- Disposable snapshot at %TEMP%/amp-swarm-audit-e8ce786
- Worker full test log at %TEMP%/amp-swarm-audit-test.log
- Orchestrator, Improver, Dogfooder and QA reports in the linked Codex threads from the original request
