# Experiment031: Rust saved-frame change gate

Date: 2026-12-20

## Goal

Add the first local component for an Orbit-style Rust screen driver: compare successive decoded screen frames and report whether enough visible pixels changed to justify a later planner call. This is inspired by Freefall's current change-gated screen stream. It does not capture a screen, invoke a model, or execute an action.

## Interface

```powershell
rustfall frame-diff PREVIOUS.png CURRENT.png PIXEL_DELTA CHANGED_PERCENT
```

The command requires equal image dimensions. A pixel counts as changed when any RGB channel differs by at least `PIXEL_DELTA` (1–255); alpha-only changes are ignored. The command reports changed pixel count, percentage, thresholds, boolean decision and comparison time in microseconds. `CHANGED_PERCENT` must be in (0,100]. Thresholds are explicit because a low threshold may trigger extra calls while a high threshold may suppress a small but meaningful UI update.

## Saved-frame measurements

Release binary, two 960×540 Experiment030 screens, pixel delta 24, changed-area threshold 0.1%:

| Pair | Changed pixels | Changed area | Gate | Scan p50 / p95 (n=30) |
|---|---:|---:|---|---:|
| same screen compared with itself | 0 / 518,400 | 0.000% | hold | 677 / 980 µs |
| safe-navigation and destructive screens | 3,691 / 518,400 | 0.712% | changed | 714 / 1,279 µs |

The runner repeated each in-memory scan30 times and stored every duration in `runs/repeat-benchmark-002/`. One-off CLI outputs are in `runs/saved-pair/`. `runs/repeat-benchmark/FAILED.txt` records an earlier runner path error before any measurement. Unit tests cover identical frames, pixel and area thresholds, alpha-only differences, dimension mismatch and invalid thresholds. Rustfall test suite passed33/33.

These are saved synthetic screenshots. The gate is not integrated with a capture loop or planner yet. The timings cover the in-memory RGB comparison and exclude image decode, process startup, frame capture and model work; they do not establish end-to-end latency or cost savings. Next: evaluate threshold misses on annotated real-app screen transitions, then wire the gate into a bounded, timestamped preview-only frame loop and count skipped/triggered model calls.
