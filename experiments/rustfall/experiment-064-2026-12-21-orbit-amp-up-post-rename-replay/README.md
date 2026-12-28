# Experiment 064: Orbit/Amp Up post-rename replay

## Question

Does the renamed Orbit package and current Amp Up adapter still parse a saved Luna plan and produce an action-free preview?

## Frozen protocol

This is a local replay of the preserved E034 Luna/Codex response, not a new provider call. It uses the E034 request, 960×540 synthetic frame, one completed response, and its receipt. Amp Up runs with a new RunId and ReplayResponsePath; Orbit creates the preview. No screen is captured, no desktop input is sent, and no provider dispatch occurs.

The first replay attempt stopped before creating a run directory because the ordinary debug Amp binary had Codex disabled. It created no one-shot marker and made no provider call. Attempt 002 used a separate offline build with the Codex feature enabled at target/orbit-e064-codex; the normal target/debug/amp.exe was left unchanged.

## Results

The current Amp Up script replayed the preserved contribution into model-plan.json, wrote orbit-plan.json, and produced a 960×540 PNG preview with zero proposed, previewed, or executed actions. Replay summary timing is null for Amp process wall time; the receipt timing and token counts in summary.json belong to the historical E034 call.

The E034 receipt records one completed GPT-6 Luna/Codex dispatch: 2,156 ms receipt elapsed, 1,243 ms first text, 825 input tokens, and 45 output tokens. It did not return confirmed USD. These are historical source-call metrics and add no cost or performance observation to E064.

The read-only audit checks byte-for-byte request, image, and response copies; model-plan equality with the saved contribution; zero actions; preview dimensions; absence of a new receipt/one-shot marker; and preservation of source receipt timing/token fields. See runs/analysis.json.

## Limits and next work

This verifies the renamed adapter and preview boundary only. The source frame came from a generated UI, so E064 is not real-app evidence and does not change the cost, speed, energy, or parity conclusion. The outstanding next step remains an authorized real-app workflow with complete task latency, confirmed billing, and valid whole-route energy. Desktop actions remain disabled.
