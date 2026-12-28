# Experiment038: target-window capture

## Frozen protocol

The six-frame Open/Open/Resolved/Resolved/Resolved/Resolved support-ticket sequence and gpt-6-luna/context2048 request are frozen in `frozen-protocol.json`. The fixture runs in its own Chrome process, temporary browser profile, and single app window. Playwright controls only this local synthetic page through Chrome's local CDP endpoint; no user window is touched.

Rustfall's explicit `capture-window HWND OUTPUT.png` command now uses Windows Graphics Capture. The first two Chromium methods, `GetDC(hwnd)` and `PrintWindow(..., PW_CLIENTONLY)`, returned black images and are preserved as failed attempts. Attempts004–007 used an isolated temporary Rust spike; attempt008 ran the integrated release binary. It captured the selected HWND, including its title bar and app surface, without capturing the surrounding desktop. The capture harness verifies the visible top-level window belongs to its dedicated Chrome PID and has the expected Northstar Support title.

## Status

Attempt001 stopped before saving a frame because its foreground constraint failed. Attempt002 (`GetDC(hwnd)`) and attempt003 (`PrintWindow`) produced black images. Attempt004 (Windows Graphics Capture HWND) produced six nonblank 1482×1041 PNGs. Attempt006 repeated the capture with corrected `window_hwnd` source metadata, but its exact full-image hashes differed between the first and second Open frames. Pixel comparison localized every difference to the Windows title bar (rows 2–44); the app surface below row45 was RGB-identical. Open→Resolved changed 9,761 RGB pixels, or0.6613% of the 1482×996 app surface, above the frozen0.02% area threshold. The title bar contains activation/composition pixels that are not part of the support page state.

Attempts007 and008 preserve each complete HWND PNG and also save an RGB app-surface crop beginning at row45. The frozen E035 0.02% gate passed on both sets of crops: frame1 seeded the first observation, frame3 was the sole subsequent gated transition, and frames2 and4–6 were exact duplicate holds. Rust `frame-diff` reported0.655862% changed pixels for Open→Resolved. All six app-surface SHA-256 hashes from the integrated binary match the spike outputs exactly. Every manifest row records crop coordinates, full-file SHA-256, and crop SHA-256. This keeps title-bar noise and WGC alpha variation out of page-state comparison without discarding the original capture.

The initially frozen `gpt-6-luna` replay packet was locally rejected before dispatch because the current reviewed Codex route requires an explicit current Astra model. Its receipt records `dispatch_count: 0`; no provider call or one-shot marker was created. Experiment039 therefore replays the accepted attempt007 crops with `gpt-6.3-astra` under a separate protocol. This is a distinct model run, not a model-matched continuation of E037.

This experiment measures one synthetic browser workflow and one isolated app HWND. It does not establish multi-app reliability, whole-desktop monitoring, Skydive/Freefall parity, or cash cost. Attempt-specific images and manifests remain under `runs/`.
