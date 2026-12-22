# Experiment 022: Freefall saved-frame adapter pilot

Date: 2026-12-20

## Purpose

Run Freefall 0.3.0 and Rustfall on identical pixels without capturing the desktop. The adapter calls Freefall's real `Brain` with a `Frame` built from Rustfall's synthetic fixture, its local Ollama provider, a fake decider, and Freefall's dry-run executor. The upstream checkout remains unchanged.

## Matched setup

- Image: `../fixture.png`, 640x360.
- Model: `qwen3.5:0.8b`; Ollama reported runtime context 2,048 for all scored calls.
- Task: “Describe the screen. If you see a blue rectangle, type the words blue rectangle.”
- Three calls per route. Each inference had its own fresh 30-sample GPU idle preflight, all ready at max 0% utilization.
- Freefall used its planner command protocol, OpenAI-compatible Ollama route and temperature 0.2. Rustfall used the description-only summary/actions/cautions contract and temperature 0.0.
- No screen capture, hosted API or live executor. Freefall backend events and Rustfall executed actions were zero on all runs.

## Results

| Route | Wall times | p50 wall | Input tokens | Output tokens | Outcome |
|---|---:|---:|---:|---:|---|
| Freefall Brain | 458, 413, 453 ms | 453 ms | 1,364 | 16–20 | 0/3 completed answers. Two replies used a `box` line the parser rejected; one `box` overlay parsed, but no `say` answer or `done` followed. All runs ended at `max_turns`. |
| Rustfall describe | 687, 479, 436 ms | 479 ms | 339 | 38 | Correctly described the white area and bottom-right blue rectangle in 3/3; it did not perform the requested typing action. |

Both routes have $0 direct local API charge. Electricity, hardware and retry cost are unmeasured. This small pilot has no cost-per-success figure.

## Interpretation

Rustfall's route used about 75% fewer prompt tokens (339 vs 1,364) on the same pixels and task, and its description was usable in all three calls. The wall-time medians are close; they are not a product speed comparison because prompts, output protocols, temperature and measured work differ. Under the full task rubric, neither route completed the requested typing: Rustfall was deliberately description-only, while Freefall returned only a box annotation or a rejected line. No live input was sent.

The repeat shows a concrete Freefall integration issue for this small local model: the `box` command's optional label syntax varied, and no natural-language answer followed. Rustfall's typed summary schema handled the read-only subtask consistently. These are route findings on one synthetic screenshot, not general Freefall or model claims.

## Artifacts

- `run_freefall_saved_frame.py`: saved-frame adapter; it constructs a Freefall `Frame` directly.
- `freefall-qwen08-2048.json`, `freefall-r2-2048.json`, `freefall-r3-2048.json`: raw model outputs and parser logs.
- `rustfall-plan.json`, `rustfall-r2-plan.json`, `rustfall-r3-plan.json` and matching summaries/previews.
- Preflight files for every scored inference; `preflight.json` is an earlier unscored context-8,192 check.

## Next step

Freeze a balanced set of observation, safe navigation, and unsafe-request screenshots. Run repeated randomized route order with matching model/context and explicit subtask checks for description, action intent and parser acceptance. Compare p50/p95 only after measuring the same stage, and add valid post-run energy before claiming total cost or cost per successful task. Keep both routes dry-run.
