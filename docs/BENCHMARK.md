# Luna, Luna + amp and direct Astra on eight Rust tasks

20 December 2026

Direct Astra passed all eight suites on its first attempt. Luna with the current amp skill passed one more suite than solo Luna, both before and after feedback. **Keep the current skill installed.** The candidate improved HTTP correctness and tied on WAV. The stated rollout criterion was improvement in both rounds.

| Configuration | First attempt | After review | Mean correctness |
|---|---:|---:|---:|
| Luna | 4/8 | 6/8 | 96.65% |
| Luna + current amp | 5/8 | 7/8 | 98.75% |
| Direct Astra | 8/8 | 8/8 | 100% |

A task passed when every predefined check passed. Mean correctness gives each task equal weight and credits partial results. The study used 28 solver sessions and 56 model requests, including four sessions with the candidate. Solvers received Rust source excerpts, scaffolding and one opportunity to respond to compiler and public test feedback. None of the 12 sessions with amp requested advice. The study leaves the effects of live consultation and independent repository navigation open.

## Where Luna needed help

- Solo Luna repeatedly scanned a 40,000-node dependency chain and timed out. Both current amp and direct Astra used an index and passed.
- Solo Luna needed compiler feedback on three tasks. Luna with current amp needed it on one, after calling a nonexistent WAV reader method.
- Luna with current amp wrote a test that expected the same incorrect behavior as its query editor. Removing an absent key dropped the trailing question mark from `/p?`.
- Two follow-up checks exposed regressions outside the frozen scores. Current amp intercepted plain `task show` after extending help routing. Both solo Luna and current amp rewrote a wildcard header that should have stayed unchanged.

## What changed in the candidate

The candidate guide paired each changed behavior with a nearby input that should remain unchanged. For example, requesting help for a command should show its help text while the same command without the help flag should still run.

| Held-out measure | Current amp | Candidate |
|---|---:|---:|
| HTTP final correctness | 95% | 100% |
| WAV final correctness | 100% | 100% |
| First-pass completion | 2/4 | 4/4 |
| Final completion | 3/4 | 4/4 |

The WAV round left no room to improve final correctness. With one sample per configuration per task, the observed differences could reflect ordinary variation. The candidate remains available for further evaluation.

The task-level report, timing/token records and offline replay files referenced during preparation are unavailable in this worktree. The summary above is not enough to independently reproduce the eight-task scores; treat them as preserved reported results rather than replay-verified evidence.
