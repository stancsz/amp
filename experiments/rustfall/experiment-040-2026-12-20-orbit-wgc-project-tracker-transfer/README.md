# Experiment040: target-window transfer to project tracker

> **Archive note.** The capture manifest and validation record contain session details and remain local.

This experiment reuses the separate synthetic project-tracker UI family from E036, displayed in a fresh dedicated Chrome app window. The integrated Rustfall release binary captures its owned HWND through Windows Graphics Capture. The six frozen states are In progress, exact duplicate, Complete, and three exact Complete duplicates.

The E035 pixel delta24 and changed-area threshold0.02% remain unchanged. Before any model replay, the local preflight must verify that the app-surface images preserve the two exact state groups and that Rust `frame-diff` triggers at frame1 and the In progress → Complete transition at frame3. No user window, desktop frame, or action is used.

## Result

The integrated Rustfall release binary captured six 1482×1041 HWND frames in a fresh dedicated Chrome process. The app-surface RGB crop below the 45-pixel title bar had two exact content states: frames 1–2 In progress and frames 3–6 Complete. The unchanged Rust `frame-diff` gate triggered at `[1, 3]` (frame 1 seed, then the meaningful transition) and `[1, 2, 3, 4, 5, 6]` in always mode. Transition area was 0.04356%, above the frozen 0.02% threshold; duplicate comparisons were 0%. There were zero model/provider calls and zero actions. The local capture record is in attempt 002 (`runs/capture-attempt-002/manifest.json`) and its pre-inference validation (`runs/capture-attempt-002/validation.json`).

This shows the capture and gate transfer to a second generated UI family. It does not establish broad app reliability or task parity.
