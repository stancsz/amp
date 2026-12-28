# Experiment051: Astra one-shot through the Rust Amp Up route

## Frozen protocol

See frozen-protocol.json (`frozen-protocol.json`). This is one reviewed gpt-6.3-astra request using the Rust target-HWND watcher, the generated invoice page, and the initial Pending state. Rust validates the exact saved request and attached client-area PNG before dispatch. Desktop actions remain disabled.

## Provider result

Amp completed exactly one non-synthetic dispatch. The receipt and response IDs match, the one-shot marker contains that receipt ID, and the served model is gpt-6.3-astra. Receipt elapsed time was 3,974 ms, with first text at 2,133 ms. Usage was 1,612 input tokens, 60 output tokens, and zero cached tokens. `estimated_usd`, `confirmed_usd`, and `subscription_units` are null, so cash and account usage are unknown.

The model correctly reported invoice `INV-731`, `$8,240.00`, and `Pending`. It proposed zero actions and one caution that the UI contains generated test data. No actions were executed.

## Runtime parser issue and offline audit

The historical Rust process exited with code 2 after the successful provider call because it accepted only a string-valued `summary`, while the request explicitly allowed summary arrays. The saved run is preserved in `runs/astra-one-shot-001`; it was not retried.

Rust now accepts a nonempty summary string or array of strings, requires `actions` and `cautions` arrays, joins summary items for the event, and records the caution count. New unit tests cover those shapes and malformed output. audit_saved_response.py (`audit_saved_response.py`) independently checks the preserved response, receipt, validation record, one-shot marker and parsed observation without changing the historical run or calling a provider.

## Limits and next step

This is one successful Astra provider call on one synthetic UI, with the historical runtime parse failure preserved. A fresh request using the repaired parser then emitted a complete Rust event in [Experiment052](../experiment-052-2026-12-20-orbit-rust-astra-parser-fix-validation/README.md). Neither receipt returned USD or subscription usage. These results do not validate the desired Luna route; [Experiment050](../experiment-050-2026-12-20-orbit-rust-luna-one-shot/README.md) records its pre-dispatch rejection.
