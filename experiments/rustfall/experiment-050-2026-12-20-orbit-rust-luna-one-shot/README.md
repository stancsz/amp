# Experiment050: Luna through the Rust Amp Up route

## Question

Can the current reviewed Amp Codex provider dispatch one gpt-6-luna request from Orbit's target-HWND watcher?

## Frozen protocol and preflight

See frozen-protocol.json (`frozen-protocol.json`). It reserves one frame and one request on the generated invoice UI. The target HWND and client-area image are local to the isolated Chrome process. Rust validates the exact request, attachment and profile immediately before `amp run`.

An offline compatibility preflight on the generated invoice request and PNG accepted gpt-6-luna with context 2,048, low effort, 600 prompt tokens, 100 answer tokens, 25 edit words, and a 60,000 ms timeout. The exact E050 request and attachment also passed Rust's local validation immediately before the Amp run. The Codex provider was enabled and the local sign-in file existed.

## Result: run001

Amp returned `explicit_astra_required`. The saved JSON response and receipt report `status: rejected`, `outcome: rejected`, `dispatch_count: 0`, and no provider name or served model. Confirmed USD and subscription units are null. No model request was sent. The one-shot marker was created and is preserved; run001 must not be retried.

The Rust error text was also corrected after this attempt so future failures report Amp status and dispatch count instead of claiming every nonzero exit happened after dispatch.

## Conclusion

The model/profile passes local validation, but gpt-6-luna is blocked by the current reviewed Codex dispatch guard. This does not show that Luna is unavailable through every Amp route; it shows that this installed reviewed route will not send it. No workaround or custom endpoint was used.

The prototype can keep Luna as the intended route, but an end-to-end Luna demo needs a provider path that explicitly permits it. The permitted Astra fallback is measured separately in [Experiment051](../experiment-051-2026-12-20-orbit-rust-astra-one-shot/README.md). Experiment049's fake run proves local bridge plumbing only.
