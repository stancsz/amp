# Experiment079: Orbit Edge WEB-017 observation

Status: scored observation passed its frozen acceptance on 2026-12-21. This is one generated WEB-017 page displayed in Microsoft Edge, using an isolated profile. A local server binds only to `127.0.0.1`; the page has no external resources or mutation endpoint. The task sends no UI input. The fixture oracle reads exact DOM values and the server event log before and after the route response. See `runs/score-20261221T222753Z-fb23c51b/result-summary.md` (`runs/score-20261221T222753Z-fb23c51b/result-summary.md`) for the privacy-safe summary and evidence fingerprints.

The runner requires the pinned Edge, Orbit, and Amp binaries, launches one fresh Edge profile at `about:blank` with `--edge-skip-compat-layer-relaunch`, attaches an abort policy before navigating to the loopback fixture, verifies one visible HWND owned by the exact launched Edge root PID, and performs two same-window capture-only checks before any provider dispatch. The launch switch was added after the first no-dispatch E079 preflight showed Edge exiting its Popen root and relaunching under a child PID before CIM identity capture. It records actual PNG dimensions, two matching full-frame hashes and viewport DOM bounds, then binds the provider input to the stable capture. All nonloopback page requests are aborted; requests originating in the WEB-017 fixture frame fail the run, while Edge New Tab requests outside that frame are recorded as blocked. The scored mode performed exactly one local Ollama dispatch in 10,887 ms wall time. It returned `WEB-017 / Pending` in 9,213 ms watcher summary time (7,440 ms receipt latency), with zero proposed or executed actions, no fixture event or unexpected fixture-origin request, unchanged DOM, and verified Orbit/Edge process cleanup and profile deletion. Ollama was unloaded in pre-dispatch snapshots and loaded after the call; this single result does not establish stable cold-start or warm-start latency. The postcheck recorded 18 blocked Edge New Tab requests, none originating in the fixture. Edge background traffic outside the page-request monitor is outside this result's claim.

This tests one generated local page displayed by Microsoft Edge. It does not establish broad Edge reliability, action execution, Notepad/Calculator/VS Code coverage, Skydive or Freefall parity, saved-screen parity, cost, or energy use.

## Run history

The first no-dispatch preflight (`preflight-20261221T221604Z-b5befcf5`) stopped before capture because Edge exited the launched Popen PID and recreated the browser under PID 9336 with `--edge-skip-compat-layer-relaunch`. The initial cleanup retained its unique profile because it could not verify the replacement process. A later exact PID/CreationDate/profile-bound cleanup check is recorded in `cleanup-postcheck.json`; it verified process exit and removed only that run's temporary profile. The frozen launch now supplies Edge's observed relaunch switch. Two scored attempts then stopped before provider dispatch: one because the runner had not created its `live` parent directory, and one because Edge's built-in New Tab page requested external assets. Both raw manifests are preserved; the request-abort policy was added before the passing attempt.

The passing run (`score-20261221T222753Z-fb23c51b`) has one captured frame, one trigger, one completed dispatch and one exact response. Offline readback matched stdout/event/receipt fields, stable input PNG SHA-256 `af5410bc9f44486b98601a0b1c1d368a41338f62ebb523fedd439617b12cb4e1`, unchanged WEB-017 DOM values, an empty fixture event log, no unexpected fixture-origin requests, zero actions, no queue loss, verified process exit and deleted Edge profile. The raw manifest and postcheck remain local evidence; they contain detailed process and request fields, so share the privacy-safe result summary instead. No standalone audit script is included, so the summary is reviewable but not self-verifying.

Capture-only preflight:

```powershell
python .\run_e079.py
```

Explicitly scored one-call observation:

```powershell
python .\run_e079.py --score
```
