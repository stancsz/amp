# Run AMP Swarm in Codex

The runtime provisions three persistent Codex conversations, connects them
through the local Rust journal and wakes the Orchestrator on a timer while a
worker turn is in progress. The Engineer proposes a read-only solution, QA
reviews it, and failed reviews return to the Engineer for a bounded revision.
The Orchestrator receives the review and reports the journal result. Agents
cannot edit the checkout.

## Start

Build the standalone CLI with cargo build --locked --offline. Use an installed,
authenticated Codex CLI that supports the app-server protocol and Luna Medium.
The runtime uses the local Codex subscription configuration. Live inference
can consume usage. Review the goal and working directory before running.

This PowerShell example uses a fresh journal directory separate from the source
checkout.

    New-Item -ItemType Directory "$env:TEMP/swarm-review" -ErrorAction Stop
    python skills/amp/scripts/swarm_runtime.py "$env:TEMP/swarm-review" --cwd . --amp (Resolve-Path target/debug/amp.exe).Path --goal "A blocked child must remain blocked until its parent is verified. Propose a guard and a regression test." --interval 5

The default interval is 900 seconds. A short interval demonstrates timed
heartbeats while a worker turn is in flight. Initial and final Orchestrator
turns also run immediately. Worker transport timeouts are at least 180 seconds and
extend to twice the interval plus 60 seconds, capped at one hour. Intervals must
be finite, positive and below one hour. The runtime runs in the foreground. A new run
requires a fresh journal directory. Run the same command without --goal to
resume the same run. State is stored under .amp. The grant expires after one
hour. The runtime stops on a revoked grant, stopped task, offline journal or
invalid response. Host actions whose outcome is uncertain are marked pending
and are never automatically repeated. Inspect the Codex conversation and
.amp/swarm-runtime.json before manually reconciling a pending action. Keep the
journal private because it contains the goal and agent summaries.

## Project ownership and parallel runs

One active Swarm is permitted per working project by default, even when journals
are in different directories. The runtime resolves the nearest Git root from
--cwd, which defaults to the current directory. For non-Git projects, always
pass the same canonical --cwd directory. Different operating-system users have
separate registries.

A rejected launch reports the active run ID and journal. To request a second
Swarm with its own Orchestrator, pass --approve-parallel-with followed by that
exact run ID on the new journal launch. A human must approve the interactive
dialog. The flag alone grants nothing. Agents must never click, control or
automate the approval dialog. Headless and CI environments deny approval.
The runtime rechecks the active run after confirmation and permits at most two
active Swarms. Resume the approved journal without the flag. Approval applies
only to that journal and does not authorize later launches. Sequential runs
need no parallel approval.

Ownership records live under ~/.codex/amp-swarm/owners outside the checkout.
A process interruption preserves ownership and the journal's pending action.
Resume the same journal after checking its state. If a host action is uncertain,
inspect the corresponding Codex conversation and reconcile it before resuming.
For an abandoned run, first confirm no runtime or host actions remain active,
back up the matching registry and journal, then remove only the abandoned
run's entry in the registry while no runtimes are running. Never remove another
active entry. Completed journal replay verifies the report before releasing
its matching ownership entry.

## Boundaries

This is a bounded, read-only review workflow. The model receives supplied text.
The runtime records agent claims and review evidence as conversation references.
It does not independently verify model reasoning or measure provider spending.
It does not support ChatGPT conversations, general-purpose project staffing, a
persistent background service, or automatic recovery from uncertain host actions.
The process must remain running for heartbeats. Use the separate Swarm playbook
for broader coordination and cross-host setup.

## Verify

Run python tests/swarm_runtime.py for parser checks. Set AMP_SWARM_TEST_BIN to
the absolute path of the offline-built amp executable and rerun for the
real-journal tests with a fake host. Live Codex behavior requires an explicitly
authorized run with the command above.
