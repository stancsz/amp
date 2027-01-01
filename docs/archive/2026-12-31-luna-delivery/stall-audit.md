# Remaining AMP stalls on Windows

This audit used the installed hooks, synthetic sessions in temporary directories and a read-only timing sample from the active local session. No remote replay or inference ran. The checkout and installed guard matched. The installed PostToolUse script differed from the checkout and ran in detect mode. The scoped Stop experiment had no active configuration.

## Fix first

1. **Turn ordering before the first verified transcript boundary.** In `thread_guard.py`, `recently_superseded` allowed C when C's first transcript check saw C start, D start, D complete. The unrelated terminal returned early. In the other direction, a fresh G prompt was denied when the transcript still ended at an unrecorded F start. A lagging terminal allowed G as expected. Establish ordering with a prompt-time transcript boundary and the matching host lifecycle. Exercise both orderings before changing the veto. Never grant tools on a mismatched ID alone.
2. **Abandoned lock.** A leftover session lock in `locked` caused two consecutive failures after 2.06 and 2.05 seconds. The file remained. No live orphan was found during inspection. Use an OS-managed lock released on process exit and test concurrent writers and interrupted owners. Never delete a lock based on age alone.
3. **Task binding.** The installed `auto_amp.py` task matcher recognized only the older workspace command in the fixture. A declaration and `focus.py demo` yielded an empty task. After `workspace.py demo`, a subsequent `focus.py new-task` still yielded demo. This can split or misdirect failure tracking. Bind to verified current session, turn and plan, preserve existing consultation receipts and reject ambiguous task changes.

## Reduce repeated work

- **Post-tool scan.** Three calls to installed `observe` over the same 8,735,223-byte log took 77.65, 74.16 and 78.57 ms. This excludes process startup, dispatch and other hook work. Cache complete records incrementally with a full rebuild on rotation, truncation or invalidation. Compare results against full replay for stops, task changes and interrupted writes.
- **Interrupted delivery.** Injecting an interruption just before acceptance left zero open outcomes and one missing checkpoint. A refreshed revision could not resume `finish-clean`. The gate still required acceptance. Provide an explicit recovery command that revalidates hashes and outstanding decisions before finishing. Keep changed evidence blocked.
- **Repeated setup.** Loading the required skill via shell before declaring triggered a missing-plan reminder on this audit. Avoid repeating the full setup instructions on an exact read of the required skill. Preserve all identity checks.

## Keep the boundary

After a scheduled Watch prompt, a bare Continue preserved Watch limits and denied an edit. A fresh ordinary task allowed the edit. Keep Watch restricted and explain how to start a distinct work request. The test does not establish that a bare continuation authorizes edits.

## Local fixes and checks

On December 31, the Windows checkout at a365c41 plus working changes and the local installed skill passed the focused checks below. The installed detector and checkpoint support differ from this checkout. The install preserved those features and existing hook configuration.

- Run `python -B tests/stale_turn.py` for first-use ordering, prompt lag, goal and Watch controls, exact skill reads, competing writers and interrupted lock ownership. The recorded automatic goal also passed a private replay. A mismatched turn still needs trusted lifecycle evidence.
- Run `python -B tests/observation.py` for plan, focus and workspace task changes, mismatched identities, stops, partial writes, damaged indexes, rewritten history and rotation. The active PostToolUse hook created its index and the current guard plan supplied the task when transcript parsing returned no ID. Live consultation and trial paths retain full replay.
- Run `python -B tests/local_batch.py` for revision and evidence checks. With the checkpoint-enabled installation this also injects an interruption before acceptance. Refresh focus and use `--local resume-finish REV` with the original ordered file/proof pairs. Changed files, altered proofs and old revisions failed. Valid recovery returned COMPLETE.
- The three scripts above also accept an installed script directory as the first argument, except stale_turn.py which takes the full path to thread_guard.py. All 11 isolated checkout detector checks passed with `python -B tests/auto_amp.py`.

### Detector timing

The staged installed observer processed the same 9,954,152-byte local log in one Python process. Full replay took 66.36, 71.40 and 64.57 ms. Building a fresh private index took 90.63 ms. Warm replay took 24.52, 16.46 and 15.83 ms with matching results. The median fell about 75%. Each warm read still hashes the old prefix to catch changed history. The index retains offsets and detector state without message bodies. These measurements exclude process startup and other hook work. No new end-to-end Luna runs, remote checks, independent QA or full CI were performed for these fixes.
