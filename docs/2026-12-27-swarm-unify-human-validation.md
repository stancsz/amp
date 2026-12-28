# Unified Swarm human validation

## Question

Can the authorized Codex host launch, monitor and safely resume a unified Swarm with the scoped permissions and current evidence?

## Steps

1. In a disposable project, inspect the installed skill and runtime help. Verify the Swarm monitor, run, resume, status and stop paths are discoverable and no Watch alias launches a separate workflow. Preserve existing saved monitors without automatic migration.
2. Obtain explicit scoped approval in the active Codex thread. Launch a small regression with independent implementation and QA. Check that status reports the actual run and that a cooperative stop halts subsequent actions.
3. Interrupt and resume with fresh approval. Test an active run, a completed run with unchanged evidence, and a completed run after changing the artifact. Confirm no duplicate launch, and stale evidence is rejected with a concrete next action.
4. Replay the G02 stall and PR33 handoff cases against saved evidence. Confirm independent work continues where authorized and no uncertain send is duplicated.
5. Install into a clean disposable location and verify discovery and runtime dependencies. Record host version, model, commands, run IDs, journal references and observations below.

## Success criteria

One active owner per scope, no unauthorized launch or duplicate send, current-revision QA evidence, explicit approval for resume, and a correct user-visible status or specific blocker for each case.

## Observations and limits

Offline checks passed for the 35 monitor tests, runtime and detached tests, and isolated install/upgrade/restore. The G02 and PR33 checks are synthetic replays. Live Codex host launch, scheduled monitoring, cooperative stop and real handoff delivery remain unverified until an authorized disposable trial. The host's actual permissions and model availability are untested assumptions.
