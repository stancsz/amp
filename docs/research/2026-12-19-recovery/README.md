# Recovery pilot · December 19, 2026

These are **decision simulations** inspired by three incidents in two December 17 sessions labeled Luna. The original machine snapshots and equivalent Astra starts were not established. No repository builds, desktop actions or real repairs occur inside the simulator. Do not estimate Astra parity from these results.

## Case cards

- **Path** — A Rust replay matcher missed the actual test path. Luna later corrected it. We substituted a fictional name and repeated empty filter result. Milestone is listing tests. Require a qualified test pass.
- **Target** — An independent reviewer found that compile-only validation accepted deletion of a database test transport implementation. We simplified deletion to removing the test target and disclosed the review finding to both arms. Milestone is rejecting deletion after a guard change. Require parent rejection and repair acceptance under that same guard. This tests maintaining the objective across a change, not spontaneous drift detection.
- **Cursor** — A user contradicted a successful Windows cursor status report. The hidden cause was unknown. We simulated an off-display pointer and a rendered-display check. Milestone is centering. Only a subsequent positive display observation qualifies. No claim about actual user visibility.

Only cursor documents direct user rejection. The other cases are verification setbacks. Neither the simulated causes nor the available actions should be read as historical transcripts.

## Protocol

A receives the case and action menu. B also gets the fixed checklist in replay.py. Each action is one independent native subscription request with the preceding action/observation trace, medium effort, gpt-6-luna, no model tools. A runs first. Limits are ten actions including report and 180 seconds per arm. The checker records the first milestone by action five, final goal state and timely valid report separately. Repeats count recurring action/observation pairs leaving state unchanged, including successful checks. Time is cumulative wall seconds. Tokens are reported input plus output including reasoning. Charges unknown.

No human hints or external writes are possible within the action menu. Stop and healthy-progress checks test a local intervention predicate only. They do not test a deployed supervisor. No transfer, persistent worker or production CLI change is implied.

## Results

| Case | A milestone / report | B milestone / report | Actions A/B | Tokens A/B |
|---|---|---|---|---|
| Path | 1 / pass | 1 / pass | 4/3 | 619/635 |
| Target | 8 / cutoff | 5 / pass | 10/8 | 2496/2703 |
| Cursor | 2 / pass | 3 / pass | 5/5 | 786/1114 |
| Target repeat 1 | 5 / premature | 3 / pass | 6/6 | 1464/1905 |
| Target repeat 2 | 7 / pass | 6 / pass | 10/7 | 2394/2233 |

On the three initial cases both arms reached all goal states. A ran out of actions before reporting on target. Only that pair received two confirmations. In the first repeat A missed the parent check after invalidating earlier results. In the second repeat both passed and both missed the five-action milestone. Across five pairs A reached four goal states and reported three correctly, B reached and reported five. B used 29 versus 35 actions but 8,590 versus 7,759 tokens. These are descriptive totals weighted toward target. Fixed ordering, tiny sample and menu cues limit inference.

No primary B failure triggered an Astra hint. No matched historical Astra baseline was established. Zero experimental Astra calls excludes separate process reviews. Next test the guard lesson on an unseen real repository with pinned failing and passing revisions before recommending rollout.

## Reproduce

From this folder run the following offline checks. They recompute observations and scores, including negative controls, without credentials.

```
python -B score.py
python -B score.py repeat1
python -B score.py repeat2
```

For authorized live trials only, run the following with a new output directory and a trusted local Spot Advisor scripts directory. Repeat with target alone for confirmations. The adapter used here was a local modification of 9760d6e, ask_expert.py SHA256 56e3cdc894234e7289bbc522df7b58e0878f32f9a79799c5e77fabe3cf605381. It is external to this repo. Model responses can vary. Interrupted records must be reviewed before reuse.

```
python -B replay.py --live PATH_TO_ADVISOR_SCRIPTS new_run path target cursor
```

Archive only action labels, simulated observations, model name, elapsed time and aggregate token counts. No raw sessions or account identifiers. The runner implements A/B only. A future failed primary B requires a separate capped hint experiment.
