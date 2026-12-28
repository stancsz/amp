> Historical guide for the retired Python Swarm runtime. Current instructions are in [AMP Swarm](../skills/amp/references/swarm.md). The commands below describe the previous implementation.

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
hour. Immediately before host dispatch, the runtime rechecks the task revision, assignment and status. Local validation and host dispatch cannot be atomic, so a change can still race with a send. Stop and reconcile already-sent work against the current assignment before continuing. The runtime pins the initial grant revision. Replacing the grant blocks new
host dispatch even if the replacement still authorizes the action. The runtime stops on a revoked grant, stopped task, offline journal or
invalid response. Uncertain host actions are listed individually in the pending
collection in .amp/swarm-runtime.json. A heartbeat can overlap a worker turn,
so both keys remain recorded until each action succeeds. Resume stops and lists
all outstanding keys, including legacy scalar records. Inspect each corresponding
Codex conversation before manually reconciling any action. The runtime never
automatically repeats an uncertain action. Keep the
journal private because it contains the goal and agent summaries.

## Directed questions

Engineer and QA turns and the Orchestrator's feedback turn receive a directory
of registered roles and their current work. The recipient can finish with its
normal response or request a peer by returning
`{"peer":"engineer","question":"Which dependency check does the patch use?"}`.
Choose another registered agent from the directory, including the Orchestrator
when appropriate. Heartbeat turns cannot initiate questions.

For example, QA can ask the Engineer to clarify the proposed guard. The runtime
sends the question to the Engineer's conversation, receives `{"answer":"..."}`
and sends the answer back for QA to review. The runtime records delivery and
generates journal acknowledgments. Each handoff allows up to two question and
answer exchanges. A responding peer must answer directly and cannot initiate
a nested question. When QA asks any peer, including the Orchestrator, the runtime requires a fresh
Engineer submission and independent QA review, even if QA could accept the
answer. This consumes a review round. The configured round limit stops the
run if another revision is required beyond the limit. Questions stay within
the bounded review workflow and grant.
Invalid recipients or responses stop the exchange. An interrupted send remains
uncertain until the corresponding conversations are inspected and reconciled. Inspect pending action keys in .amp/swarm-runtime.json and peer_exchanges in the completed result to trace the exchange and its revision.

To exercise discovery, use a goal such as the following with a fresh journal
and the command above.

    --goal "Review a dependency guard. In the first round ask the role responsible for implementation to clarify how it handles a stopped child. In the second round independently review the revised submission and approve only if it meets the goal."

The runtime routes the request through Codex turns. This exchange does not
delegate host permissions or create additional agents.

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
A process interruption preserves ownership and all outstanding host action keys.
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
