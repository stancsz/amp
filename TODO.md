> [Orbit uses CursorTouch Windows MCP directly](experiments/rustfall/README.md). Earlier Orbit plans and results below are archived.

# TODO

- [x] Rename the Rust driver package and CLI to **Orbit**. Keep **Amp Up** as the Amp adapter and preserve historical experiments/rustfall paths and artifacts.
- [x] Keep RUSTFALL_* configuration and %LOCALAPPDATA%/Rustfall data compatible through aliases, legacy RunId/one-shot checks, and an explicit no-overwrite migration script.
- Compare Orbit with Skydive and Freefall on authorized real-app workflows using completed-task success, full latency/retries, confirmed cost, and valid whole-route energy; keep desktop actions disabled while safety evidence is incomplete.
- [x] Add an opt-in bounded stop after the configured dispatch count while keeping FRAME_COUNT as the hard limit; record the stop reason and any pending trigger frames. E067 returned 7.596 seconds sooner than E066's one-run watcher and reduced the post-response tail from 6.335 seconds to 45 ms; repeatability remains unproven.
- [x] Describe captured images accurately as target-window images that may include title-bar pixels.
- [x] Route `amp-up.ps1` and Orbit's live target-window watcher through a shared Rust Amp validation, one-shot dispatch, and receipt-verification boundary. E068 fake and single Luna wrapper audits pass; broader real-app parity and economics remain open.
