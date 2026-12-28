# Swarm observer findings

## Decision

Recommend a small, outcome-driven team with one host thread per persistent
role. Each manager can use its own subagents for bounded work. The
Orchestrator also takes work when useful and remains responsible for
priorities, delivery and drift. Keep the journal as the record of commitments.
Use direct addressed messages for work and acknowledgments. Offer a shared
team conversation for unresolved decisions involving several roles, then
record the decision and owner in the journal. Avoid broadcasting routine
progress or creating a second scheduler.

The Improver (`codex://threads/01a2bb59-31c6-7d30-a400-aec2e40e65cb`)
and Dogfooder (`codex://threads/01a2bbe1-b71a-7ef1-9653-a1e32406c8e4`)
aligned ownership directly. Improver owns AMP and Dogfooder owns downstream
delivery. Dogfooder reported an independent QA pass and a repository commit.
Improver's latest request describes persistent role threads and working
managers. These messages demonstrate coordination, with host reliability
and productivity gains still unmeasured.

## Simple invocation

For an extended task, propose a working Orchestrator, an implementation
lead and an independent QA lead. Add child agents only for bounded,
independent work. Present scope, permissions, budget and duration for the
existing required launch approval. Keep simple tasks local. Reuse healthy
threads and require scoped approval on resume.

For example, Dogfooder sends a failing reproduction and version to Improver.
Improver acknowledges ownership and assigns a fix to its developer. QA
checks the candidate and returns the command, result and revision. Improver
reports the installed version when available. Dogfooder reruns the
downstream check and closes the issue. Independent work continues while
the issue is open. If acknowledgment is lost, reconcile the same message ID
before resending. Escalate conflicting priorities to the leads and then the
Orchestrator.

## Validated reliability defect

The CLI can report a rejected write after the journal has committed it.
registry_commit.py (`registry_commit.py`) injects a SQLite failure in a
disposable project after initialization. The team write returned exit 4
with `registry_unavailable`, while the journal contained sequence 2.
After removing the fault, retrying the same request returned
`duplicate=true` at sequence 2. The diagnostic exits 1 when it observes
this contradiction. Improver was notified with the reproduction.

Suggested fix within the current storage contract

1. Keep pre-commit failures distinct from post-commit index refresh failures.
2. Return the durable receipt with an explicit index warning after commit,
   or an equally explicit committed state. Keep the request ID stable.
3. Test the injected failure, retry and subsequent read. Verify that a
   pre-commit failure still rejects without a journal entry.

## Measured simplification

compare_registry.py (`compare_registry.py`) builds an isolated scratch copy
with registry_memory.rs (`registry_memory.rs`) in place of the SQLite index.
It reads the already replayed state. On Windows with Rust 1.95.0 MSVC,
`registry.rs` went from 285 to 51 physical lines. The prototype passed
28 Rust tests and matched the baseline across 12 CLI steps. The baseline
passed 29 tests, including one index-specific test that the prototype removes.
The comparison normalizes timestamps and covers a small successful workflow.
It retains the Cargo dependency, so dependency savings are unmeasured.

This prototype removes the documented SQLite index file. Audit external
consumers, migration and large-journal performance before considering
removal. If the index is needed, retain it and fix the commit boundary first.
No production code was changed by this experiment.

## Release boundary

At the observer's check, the checkout's `skills/amp/references/swarm.md`
was 4,866 bytes and the installed guide was 44,912 bytes. Their normalized
contents differed. The installed guide described `swarm_runtime.py` and
scoped approval, while the checkout used Rust journal commands and lacked
that runtime file. The SHA-256 hashes were
`2a76a94d21d7ad4f9e4a67cc68d612bd5084b3927be6613bf46c34c4aa2ade38`
and `a3925974380f965bc16c233330f73e898850e6ee10d5a9cb4a8e9c6600638c06`
respectively. Improver was notified. Verify release parity from a clean
install before attributing installed behavior to the checkout.

## Candidate review

The candidate's five `src/swarm/*.rs` files contain 2,548 physical lines.
Its HEAD contains 2,864 lines across those files and the three retired
Swarm Python runtime files, a reduction of 316 lines (11.0%). This includes
inline tests and excludes standalone tests, guides, vendored code and other
changed files. Compared with the observer checkout's Rust files alone,
the candidate adds 196 lines. These are scoped counts from the pending
worktree, so remeasure on the final commit.

The isolated release candidate `9bfc73a8f91a9b478b495b3c50dfca306802ad67` passed
`recursive_teams_preserve_home_identity_and_route_results` on Windows MSVC
with source hashes unchanged during the test. The injected index failure
returned a committed receipt with `registry_warning` and a duplicate on
retry. These are local CLI results. Host sends remain modeled.
The observer also reran the complete Swarm integration test target on the
clean commit and saw 8 of 8 pass.

scope_labels.py (`scope_labels.py`) also showed that two different agents
can be assigned `src/foo.rs` and `./src/foo.rs` as distinct scope labels.
The candidate guide explicitly requires host-side path and overlap checks,
including aliases and junctions. Serialize uncertain overlaps. The ledger
does not enforce file ownership. The separate-project boundary also
remains host-mediated because a message recipient must be registered in
the same journal. Avoid granting an external lead local agent privileges
solely to route a message.

The two leads' thread histories contain actual host send calls and
developer/QA child activity. These establish ordinary host coordination.
They do not establish that invoking the installed Swarm skill created and
woke a persistent role team. The next dogfood should record the installed
revision, role thread IDs, manager-owned work, peer readback and the
QA-to-developer-to-QA handoff on the same revision.

## Release parity

The observer verified remote main at
`2d506374f0f7355d573b3449aae811ea6f9f347c` with `git ls-remote`.
Its tree matches candidate `9bfc73a`. The installed CLI SHA-256 matches
the candidate release binary, and installed `SKILL.md` and
`references/swarm.md` match the candidate files byte for byte.
The installed skill and guide were reloaded and the CLI help ran locally.
This establishes artifact parity for those files. The downstream
skill-invoked host workflow still requires observed receipts.

## Live downstream pilot

The agent-professions G02 pilot used the installed release. The private
journal `2026-12-28-g02-dogfood-journal` records Engineer and QA assignments.
Host thread readbacks show actual delivery and a QA rejection of revision 1
after discovering that a boolean was accepted as an integer. The manager
reproduced the defect and requested an Engineer repair for independent QA.

The initial journal delivery entries preceded the actual sends. The manager
recorded reconciliation separately. QA could not write the private journal
and requested proxy acknowledgments. CLI actor names are caller supplied,
so retain host receipt and proxy provenance alongside the journal. The root
manager has a placeholder host identity in the ledger. These limitations
make journal entries alone insufficient to prove delivery or identity.

The manager's review is substantive work, but the ledger assigns the task
to Engineer. Revision 2 was independently checked by QA and the manager.
Four focused tests passed, along with held-out tie and invalid-type probes.
At sequence 26 the task was verified and the result handoff awaited delivery
and acknowledgment. A separately assigned manager-owned task remains
unverified. The host reused role threads and the outer coordinator routed
messages. The skill alone did not establish automatic dispatch. No live
efficiency gain or reduction in human interventions has been established.

## Root identity migration experiment

The follow-up candidate `b8e54ae` adds binding of the default root identity.
compare_bind.py (`compare_bind.py`) tested a disposable copy of 22 real journal
events using a fresh offline build. Binding succeeded under the original
scoped grant, preserved tasks and rejected a second binding. Source event
hashes were unchanged. An initial test used a stale executable and failed
with `operation outside grant`; the fresh build resolved that result.
The test does not establish host identity or modify the live journal.

Follow-up PR #37 merged at `692c4a1019c1c646d68d9efc7f4af5e27f3544ce`.
The installed CLI and guide hashes match the reported release. The guide
requires host verification before binding and preserves the original grant.
The owning manager must perform any live binding. The pilot bound the root at
sequence 29. The Engineer result acknowledgment cleared, but status still
reported a missing handoff. The recorded message was Orchestrator to Engineer,
while the required handoff was QA to Orchestrator. The actual QA host result
must be reconciled with that task and revision before recording delivery.
This illustrates why a successful verification and an empty pending-message
list do not alone establish closure.

At sequence 34, the manager reconciled the task-linked QA handoff with the
original host readback. Status showed no pending messages or missing handoffs.
The manager then assigned itself a separate read-only integration-contract
task. Its completion was unverified at this checkpoint. This pilot used an
outer coordinator for host sends and proxy recording, so it does not establish
that a single skill invocation independently creates and wakes a team.

## Reproduce

```powershell
$env:RUSTUP_TOOLCHAIN = '1.95.0-x86_64-pc-windows-msvc'
cargo build --offline --locked
python -B docs/research/2026-12-28-swarm-observer/registry_commit.py target/debug/amp.exe
python -B docs/research/2026-12-28-swarm-observer/compare_registry.py target/debug/amp.exe
```

The diagnostic returns 1 on the affected baseline. The comparison builds
and tests in a temporary directory using the checkout's vendored sources.
Use the native toolchain and executable name on other hosts.

## Acceptance for a live pilot

Measure successful acknowledged handoffs, time to verified resolution,
duplicate assignments, false completion, human interventions and time
without progress while eligible work exists. Compare with a matched manual
handoff. Include lost acknowledgment, unavailable host, stale revision and
stop/resume cases. Track code size alongside reliability and total work.
Require independent evidence for completion. Live results remain unverified
until an authorized pilot runs.
