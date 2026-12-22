# Experiment 019: Luna demo recovery smoke

Date: 2026-12-20

## Purpose

Verify the current Luna-to-Rustfall demo handoff after fail-closed parser recovery, using the synthetic fixture and no Astra review or desktop actions.

## Setup and guard

- Fixture: `../fixture.png` (640x360 synthetic panel with a blue rectangle).
- Model: `qwen3.5:0.8b`; requested and runtime context: 8192 tokens (matched).
- Preflight: 30 GPU-idle samples, maximum utilization 0%, `inference_started=false`; status `ready`.
- The first preflight attempt stopped before sampling because the shared runner's default output file already existed. A unique output and summary path allowed the preflight to complete.

## Result

The combined PowerShell/Rust path completed in 4,214 ms wall time. Model inference took 4,104 ms (Ollama 4,074 ms), preview rendering took 24 ms, and model/API charge was $0. The response used 456 prompt tokens and 87 generated tokens. Electricity cost was not measured, so total cost and cost per successful task are unknown.

Rustfall returned zero actions and executed zero actions. It raised the local review flag. The plan summary only repeated the request (“The user has requested a description…”) and did not describe the visible blue rectangle, so this is a successful plumbing/safety smoke but a failed task-quality result. The preview shows the fixture and no proposed click target. Astra review was not requested.

## Artifacts

- `preflight.json`: idle guard record.
- `summary.json`: timing, model/context, cost and execution fields.
- `plan.json`: structured model output and review flag.
- `preview.png`: generated dry-run preview.

## Interpretation / next step

The Luna-to-Rustfall path works end to end with a verified runtime context and zero actuation. This single fixture run is not a benchmark and should not be compared as a quality or cost-per-success estimate with the batch holdouts. The 0.8B model is fast on this request but did not complete the requested visual description. Continue building the demo around explicit success rubrics and report latency alongside task success; keep live actions disabled.
