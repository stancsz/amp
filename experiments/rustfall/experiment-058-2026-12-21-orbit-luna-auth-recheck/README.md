# Experiment058: Orbit Luna API metadata recheck

At 2026-12-21 00:29 UTC, a metadata-only `GET /v1/models/gpt-6-luna` using the local `OPENAI_API_KEY` returned HTTP401. The key was present, but its value and response body were neither printed nor saved. The check sent no inference request.

This is a new observation; it does not alter Experiment053's one-shot failure or authorize reuse of its RunId. The direct Luna route remains blocked before the model can return task results or usage. Current speed, quality and cost comparisons therefore have no observed direct Luna result. Experiment056 still supplies a single real Astra-through-Amp/Rust plumbing observation and token-based price estimates only.

Next action: after the local API credential is corrected, run the same frozen one-frame invoice task with a fresh experiment and RunId, preserving one-request/no-retry behavior. Continue to report actual usage and provider latency separately from public rate-card estimates; keep capture, parsing, review and whole-route energy in the end-to-end measurements.

See auth-check.json (`auth-check.json`), [Experiment053](../experiment-053-2026-12-20-orbit-rust-luna-api-provider/README.md), and [the current Orbit/Freefall research note](../../../docs/research/2026-12-20-orbit-skydive-freefall-update/README.md).