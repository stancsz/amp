# Run AMP Swarm in Codex

The runtime coordinates an Engineer, independent QA and an Orchestrator using
persistent Codex threads and the local AMP journal. The Engineer implements
within the approved workspace. QA inspects changes and runs checks. Failed
reviews return to the Engineer up to the approved round limit. The runtime
also executes approved acceptance commands and checks workspace stability.

## Approval and launch

Build the standalone CLI with cargo build --locked --offline. Use an
installed authenticated Codex CLI with app-server support and Luna Medium.
Live inference consumes usage. Use a separate journal directory and a private
approval thread. Create a JSON file of acceptance commands as argument arrays,
for example [["python","-m","unittest","discover"]]. The runtime executes these commands directly on the host, outside the worker sandbox. Review the commands and the code they invoke before approving.

Prepare the proposal using the same arguments you intend to launch.

    New-Item -ItemType Directory "$env:TEMP/swarm-work" -ErrorAction Stop
    $argsSwarm = @("$env:TEMP/swarm-work", "--cwd", ".", "--amp", (Resolve-Path target/debug/amp.exe).Path, "--goal", "Implement the requested guard and verify both paths.", "--checks", "checks.json")
    python skills/amp/scripts/swarm_runtime.py @argsSwarm --describe-approval

Show the complete proposal in the originating Codex thread and wait for
explicit user approval. Launch with that thread's ID.

    python skills/amp/scripts/swarm_runtime.py @argsSwarm --approval-thread THREAD_ID

An approved launch runs in a supervised background process by default.
Add --foreground to both proposal and launch for a foreground run. A proposal
binds execution mode, workspace, journal, goal, checks, limits, heartbeat
interval, parallel target and saved checkpoint on resume. A changed scope
requires fresh approval. Approval is read from the identified thread.
The background process checks for new user messages and stops on revocation.

The default heartbeat interval is 300 seconds. Intervals must be at least
300 and below 3600 seconds. The default maximum duration is 3600 seconds,
maximum rounds four, and per-check timeout 900 seconds. Set --interval,
--duration, --max-rounds or --check-timeout before approval to change limits.
A heartbeat is supervision, not evidence of progress. Stale assigned tasks
trigger workspace inspection. Only a new changed snapshot is recorded as
progress. After two consecutive stale inspections of the same active
Engineer turn and unchanged workspace, the runtime rechecks authority and
sends one turn/steer request asking for the next authorized check or blocker.
The request binds the expected turn ID. A changed snapshot or turn cancels
the intervention. Unsupported, rejected or uncertain steering stops
supervision without retrying or starting another turn. Inspect the existing
conversation before any approved resume.

## Status, stopping and recovery

    python skills/amp/scripts/swarm_runtime.py "$env:TEMP/swarm-work" --status
    python skills/amp/scripts/swarm_runtime.py "$env:TEMP/swarm-work" --stop

Status reports the detached receipt and recent sanitized progress events.
Events distinguish waiting from submitted changes and executed checks.
The private run directory under .amp/swarm-detached contains the result
and progress log. Stop requests cooperative cancellation. An interruption
leaves ownership and uncertain host actions for inspection. No process
automatically resumes after interruption. Inspect the journal and Codex
conversations before reconciling uncertain actions. A new resume needs fresh
approval. Do not remove ownership while a worker may still be active.
A timeout after dispatch is uncertain and is never automatically redispatched.

## Verification and delivery

A passing QA response alone does not finish a run. The runtime requires
changed workspace content, recorded successful QA commands, passing approved
acceptance commands, stable workspace hashes and matching acknowledged
journal handoffs. The QA return report must identify the verified task and
revision and reach the Orchestrator. The run then waits for delivery to its
originating thread. Copy the exact delivery_report returned by the runtime
into an assistant message in that thread. Then run

    python skills/amp/scripts/swarm_runtime.py "$env:TEMP/swarm-work" --confirm-delivery

The command reads back the exact report, rechecks the workspace and journal,
and releases ownership only after successful readback. It does not send
messages. The report includes a digest binding the full local result. A user
reply is not required. If the report is missing or the workspace changed,
confirmation fails and ownership remains held.

Each handoff permits at most two directed peer question and answer exchanges.
A QA question requires a revised submission and independent review. Invalid
recipients, revoked grants and uncertain sends stop the workflow. Workspace
snapshots include tracked and unignored files, including pre-existing changes,
and exclude .amp and .git. Non-Git workspaces are walked without following
directory links. Snapshot differences alone cannot establish semantic correctness.

## Ownership

Only one Swarm may own a working project by default, including when journals
are in different directories. The registry is under ~/.codex/amp-swarm/owners.
A second run requires explicit scoped approval with --approve-parallel-with
RUN_ID. The registry rechecks the target before acquiring ownership. At most
two runs may coexist. For an abandoned run, confirm no runtime or host actions
remain, back up the matching journal and registry, and remove only the abandoned
entry while no runtimes are active.

## Boundaries and offline tests

The Engineer and QA each request workspace-write with network access disabled and check
the effective policy before starting or resuming a thread. The Orchestrator
is read-only. The runtime does not publish, deploy, create additional agents
or authorize external services. Local hashes and model reports cannot prove
semantic correctness on their own. Journals and logs can contain private text.

Run python tests/swarm_codex.py, python tests/swarm_persistent.py and
python tests/swarm_detached.py and python tests/swarm_regression.py. Run python tests/swarm_runtime.py with
AMP_SWARM_TEST_BIN set to the absolute path of the offline-built AMP
executable to include real-journal tests with a fake host. No live inference
is required by these tests.
