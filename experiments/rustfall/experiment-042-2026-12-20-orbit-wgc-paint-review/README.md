# Experiment042: native Paint host transfer

This experiment moves the production Rust HWND capture and unchanged E035 gate into a third distinct Windows app host, Microsoft Paint. The visible image content consists of two generated review-card states for RQ-824. The app workflow is opening and observing images in Paint; the content is synthetic.

No existing Notepad process is touched. The harness launches Paint only with experiment-owned PNGs, requires exact window/process ownership, and checks foreground ownership before sending the single file-open transition. The six-state protocol, no-action boundary and gate indices are frozen in frozen-protocol.json (`frozen-protocol.json`).

## Result

No gate pass or model replay is claimed. The first Paint capture attempt showed an unrendered window and stopped before any transition input. Attempts002–004 preserved safe aborts when the experiment HWND was occluded by the full-screen ChatGPT shell or could not acquire foreground. Attempt005 successfully captured six frames, but Paint opened the second image into a different HWND; the unchanged per-window gate correctly rejected that sequence. Attempts006–008 preserved the same-HWND draft capture and stopped before supplying a path because the file picker/foreground ownership checks did not pass consistently. No provider calls or model actions occurred, and the existing Notepad window was never touched.

Capture attempt005 contains both visible states for later visual reference; its frames are not a valid gate sample because they came from different HWNDs. Capture attempt006 contains two valid owned Paint draft frames. The run artifacts preserve each failure. This exposes a limitation of the current Windows foreground automation path under the full-screen ChatGPT shell. The production target-HWND capture itself rendered the Paint card correctly in attempt006.

Attempt 008 again found the target Paint HWND covered by ChatGPT at its titlebar point after a temporary topmost request. The harness stopped before click or key input. The repeated occlusion is specific to this desktop session and ends this Paint host attempt. No accepted gate sample or inference was run.
