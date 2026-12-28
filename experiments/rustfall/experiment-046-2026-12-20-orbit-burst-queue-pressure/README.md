# Experiment046: Orbit burst queue pressure

This test uses a generated invoice queue UI, separate from the project-tracker fixture. Orbit samples one isolated Chrome HWND every250ms while a single Amp Up worker validates and dispatches accepted changes through reviewed `gpt-6.3-astra`. The pending queue holds two frames. When full, the runner drops the new trigger and records its frame and visible status. No desktop action is enabled.

The frozen task is to report invoice INV-731, its amount, and current status. Five visual states triggered during a12-frame,4.053-second watch. Amp accepted three calls; two transitions (Flagged and Needs review) were dropped because the queue was full. All three dispatched frames were read correctly. Queue waits were5ms,4.201s, and8.533s, so later accepted observations were already stale by the time inference began.

The three calls used4,857 input and102 output tokens, or1.0734 estimated Standard credits. The hypothetical API Standard list equivalent is$0.042936; actual USD and subscription units are unavailable. Receipt latency was3.509s p50 and3.673s p95. Estimated end-to-end time from watcher start to the last completed result was14.465s. These are single-run measurements.

This exposes a queue-policy problem: drop-new preserves older pending screenshots while losing later UI state. For a “what is the current state?” request, a latest-pending replacement policy may reduce stale work; it must report every coalesced transition because intermediate states can matter in other tasks. Experiment047 tests that policy on this same frozen task with fresh RunIds.

## Evidence

- Frozen protocol (`frozen-protocol.json`)
- Audited analysis (`analysis.json`)
- Saved watcher events and bridge manifest (`runs/burst-attempt-001/`)
- Per-call review and receipt records (`runs/burst-attempt-001/amp-runs/`)

The result is synthetic and does not estimate general task success, actual subscription cost, whole-PC energy, or Skydive/Freefall parity.
