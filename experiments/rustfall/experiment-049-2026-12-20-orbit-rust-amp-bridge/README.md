# Experiment049: Rust-owned Amp Up target-window bridge

## Question

Can the Rust Orbit driver own target-HWND capture, frame gating, a bounded queue, and reviewed Amp one-shot requests without the Python inference worker?

## Frozen protocol

See frozen-protocol.json (`frozen-protocol.json`). The isolated Chrome invoice page is generated test data. Rust samples one selected HWND, sends only initial or changed client-area frames, and runs the local fake provider. No real model, desktop action, or user window is involved.

The runner is run_fake_smoke.py (`run_fake_smoke.py`). It starts a private Chrome profile, identifies the single window owned by that process, and asks the release Rust binary to use the `latest-state` queue with capacity two.

## Results: run004 and final-code run005

Run004 captured 12 frames in 4,621 ms and found two gate triggers, frames 1 and 8. After tightening full-profile, served-model and receipt-ID checks, run005 passed on the final Rust binary: 12 frames in 6,138 ms, triggers at frames 1 and 9, and two sequential fake-provider dispatches. Both run005 Amp validations and receipts matched the full requested profile; each had `dispatch_count: 1`, `served_model: fake`, and `synthetic: true`. The queue reported no dropped or coalesced frames. Proposed and executed action counts were zero.

Final-code per-call measurements were:

| Frame | Amp validation | Amp process wall | Fake receipt elapsed | Queue wait |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1,388 ms | 1,217 ms | 1,197 ms | 0 ms |
| 9 | 1,344 ms | 1,523 ms | 1,477 ms | 0 ms |

The fixed fake response was `Synthetic brief`. These timings measure local fake-provider and CLI overhead, not Luna or Astra inference latency. The receipts had no token usage or billing values, so these runs establish no provider cost. The synthetic harness changed the invoice to Approved and then Paid after the two completed events; the remaining planned transitions were not reached.

## Preserved failures

- `runs/rust-fake-smoke-001`: stopped before Amp validation because the harness created the driver output folder first.
- `runs/rust-fake-smoke-002`: stopped before Amp validation because Rust had not created the `amp-runs` parent folder.
- `runs/rust-fake-smoke-003`: one synthetic request and receipt completed, then the driver rejected the fake provider's fixed freeform `Synthetic brief` as if it were model JSON.
- `runs/rust-fake-smoke-004`: successful synthetic plumbing pass after those fixes.
- `runs/rust-fake-smoke-005`: final-code smoke after stricter receipt/profile checks.

Each one-shot attempt has separate artifacts. No attempt's RunId or marker was reused.

## Limits and next step

This proves the Windows target-HWND → Rust gate/queue → local Amp validation/one-shot/receipt path. It is one generated UI and one fake run; it does not measure model quality, real inference speed, subscription usage, USD cost, energy, or Skydive/Freefall parity. The first live model check is recorded separately in [Experiment050](../experiment-050-2026-12-20-orbit-rust-luna-one-shot/README.md) and [Experiment051](../experiment-051-2026-12-20-orbit-rust-astra-one-shot/README.md).
