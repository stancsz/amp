# Experiment043: integrated target-window watcher

This is the first end-to-end exercise of Rustfall’s new `watch-window` command. It launches a dedicated Chrome app window showing the separate project-tracker fixture, selects that owned HWND, and samples it six times at a frozen 500ms interval. CDP changes the fixture only after Rust reports frame2 captured. The watcher maps each WGC frame to the Windows client area using the HWND-to-frame scale, applies pixel delta24 / area threshold0.02%, emits one flushed JSON event per sample, and saves only the initial frame and threshold-crossing frames.

No provider call or action execution occurs in this experiment. The expected gate triggers are `[1,3]`; the expected saved frames are `trigger-frame-0001.png` and `trigger-frame-0003.png`. See frozen-protocol.json (`frozen-protocol.json`).

## Result

The first watch attempt failed before emitting any event: the client coordinates from Win32 did not align with the physical WGC frame at this host’s DPI. The ROI code now derives X/Y scale from the window bounds and capture dimensions; a unit test covers a 1.5× mapping. Attempt002 passed preflight.

The watcher captured six frames from one owned Chrome HWND. It triggered at frames `[1, 3]` and saved only those two PNGs. The In progress → Complete transition changed 0.04280% of app pixels, above the frozen 0.02% threshold. The four duplicate comparisons each changed 0.0%. There were zero provider calls and zero actions.

Capture p50/p95 was 81/267ms per frame, with the initial WGC startup included. Frame comparison p50/p95 was 2,070/2,754µs. The six-frame watch completed in 3.204s at the 500ms requested interval. The output crop was 1460×1029; this Chrome app uses custom title-bar rendering inside its reported client area, so this run does not prove that the crop excludes title bars across apps.

Audited details are in attempt002 validation (`runs/watch-attempt-002/validation.json`), raw events (`runs/watch-attempt-002/events.jsonl`), and manifest (`runs/watch-attempt-002/manifest.json`). The two saved trigger frames were then reviewed and replayed through Astra in [Experiment044](../experiment-044-2026-12-20-orbit-watch-amp-astra-demo/README.md). This proves the file-based watcher output can feed Amp review and receipt handling; model dispatch was post-capture, and the UI content remains synthetic.
