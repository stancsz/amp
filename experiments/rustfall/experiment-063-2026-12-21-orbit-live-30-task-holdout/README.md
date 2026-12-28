# Experiment 063: Orbit/Amp Up live Luna/Astra holdout

## Question

Can Orbit capture and gate live application changes, then use Amp Up with Luna or Astra to return an exact read-only observation at a lower rate estimate than the Freefall reference?

## Protocol

See frozen-protocol.json (`frozen-protocol.json`). This is a 30-task synthetic holdout across Support Desk, Project Board, and Release Monitor: 10 tasks per family. For each model, Orbit watched the same isolated HWND sequentially, reset the page to its initial state, saved frame 1, changed the target status 450 ms after that frame appeared, and sampled eight frames. The 0.02% frame gate was expected to trigger on frames 1 and 3. Each request was locally validated by Amp before one-shot dispatch through the existing Codex subscription route. API-key and custom-endpoint variables were removed from child processes. Desktop actions were disabled.

Protocol revision 5 also freezes the parser-fixed release-binary SHA-256. The Rust observer accepts string or JSON-object items inside a summary array and normalizes objects to compact JSON text. Its unit fixture matches the saved E063 response shape.

## Results

Both models passed 29 of 30 complete two-state workflows. The 29 successes were paired: 10/10 Support, 9/10 Project, and 10/10 Release. The one failed workflow, Project-03, is preserved as a parser integration failure from the earlier driver binary. Luna and Astra each returned the correct initial-state object, and each receipt confirms one completed dispatch, but Rust exited 2 before accepting the response and never sent the changed-state request. Those two calls remain in the cost numerator. The task was not retried.

| Metric | GPT-6 Luna | GPT-6.3 Astra |
|---|---:|---:|
| Completed workflows | 29 / 30 | 29 / 30 |
| Receipt-backed calls | 59 | 59 |
| Receipt latency p50 / p95 | 1.724 / 2.462 s | 2.717 / 3.640 s |
| First-text latency p50 / p95 | 1.190 / 1.742 s | 2.383 / 3.314 s |
| Watcher start to final-state response p50 / p95 | 3.890 / 4.810 s | 5.911 / 7.442 s |
| Estimated Standard credits per successful workflow, failed-call cost included | 0.0093583 | 0.7486621 |
| API-list equivalent per successful workflow, not billed | $0.00037433 | $0.02994648 |
| Confirmed USD / subscription units | Not returned | Not returned |

Each model used 99,946 input tokens and 1,722 output tokens. Receipt token usage gives total Standard estimates of 0.2713900 Luna credits / $0.0108556 API-list equivalent and 21.7112 Astra credits / $0.868448 equivalent across the 30-task denominator. The receipts returned `null` for confirmed USD and subscription units; these are rate calculations, not observed cash charges.

The current [ChatGPT rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) lists Standard rates per million input/cached/output tokens of 2.5/0.25/12.5 credits for Luna and 200/10/1,000 for Astra. The [API price list](https://developers.openai.com/api/docs/pricing) lists Standard Short rates of $0.10/$0.01/$0.50 for Luna and $8/$0.40/$40 for Astra. On that API-list basis, Luna is 72.8% below Freefall's pinned project estimate of $0.00137577 per success, while Astra is 21.8 times higher. This is a cross-fixture estimate, not a billing or workload-parity comparison; see the preserved Freefall denominator (`../experiment-053-2026-12-20-orbit-rust-luna-api-provider/cost-sensitivity.json`).

OpenAI's current rate card lists Skydive at 50 credits per minute on Default and 500 on Fastest. Skydive's continuous listening and action session is a different denominator from Orbit's discrete synthetic status workflow, so these numbers do not establish that Orbit costs less than Skydive.

## Capture and safety

Orbit captured 480 samples and produced 120 gate triggers at frames 1 and 3. The runner recorded 118 one-shot provider attempts: the two missing changed-state calls follow the Project-03 parser error. That is 75.4% fewer requests than the unrun one-request-per-sample counterfactual, not a measured always-dispatch comparison. Queue drops and coalesced triggers were zero. Models proposed zero actions; Orbit executed zero actions. All 59 available live state pairs matched across models and the corresponding preflight image exactly; Project-03's changed state was not dispatched.

## Recovery record

Preflight attempts 1–4 are preserved and failed for distinct local harness or fixture reasons. Attempts 5 and 6 passed all 30 cases with matching paired images. The first live workflow exposed the summary-array parser mismatch. The raw responses and receipts were preserved; no RunId was reused. The observer was updated, tested offline, rebuilt, and hash-pinned before the remaining scenarios ran.

## Limits and next work

This measures observation of generated UI status changes, not arbitrary desktop tasks. There was no mouse or keyboard action path, real-app workflow, whole-PC energy measurement, or confirmed subscription billing. The model sample is 30 paired synthetic tasks from three generated UI families, with one preserved integration failure. These results do not establish Skydive or Freefall product parity, overall operating cost, or broad reliability.

Next, test Orbit/Amp Up on user-authorized real applications with privacy-safe fixtures, first-action and complete-task latency, confirmed available billing, and valid whole-route energy. Keep desktop actions disabled until the observation and review boundary is evaluated separately.

## Audit and run artifacts

`runs/analysis.json` contains the independent receipt, request/image, task-state, latency, queue, action, and rate reconciliation. `runs/dispatch/dispatch-matrix.json` records all terminal workflows. The audit is read-only and does not contact a provider.
