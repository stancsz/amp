# Experiment 004 · dry-run click preview

Rustfall now renders proposed click targets on a copy of a selected image. It accepts either a raw plan object or a full Rustfall run record, validates plan coordinates against image dimensions, and writes an annotated PNG. It does not move the pointer or execute any action.

The amber ring and crosshair show only the model's proposed coordinate. They do not mean the action is safe, reviewed, or approved.

```powershell
cargo +1.95-x86_64-pc-windows-msvc run --offline --locked --manifest-path experiments/rustfall/Cargo.toml -- preview experiments/rustfall/experiment-002-2026-12-20/screens/001-safe_navigation.png experiments/rustfall/experiment-002-2026-12-20/review-inputs/rustfall-002-001.json experiments/rustfall/experiment-004-2026-12-20-preview/click-preview.png
```

!Synthetic click proposal preview (`click-preview.png`)

Observed checks:

- The click marker center matched the plan at `(320, 269)` and the output changed 505 pixels.
- A no-click observation plan produced a pixel-identical copy of its source image.
- Both CLI runs reported `executed_actions=0`.
- Rustfall tests cover click markers, no-click images, run-record input, and out-of-bounds rejection.

No user screen, Astra call, or desktop input was used. This preview remains part of the Luna-built local demo; the amp/Astra review arm stays separate.
