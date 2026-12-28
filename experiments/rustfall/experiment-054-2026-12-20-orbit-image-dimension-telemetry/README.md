# Experiment054: Orbit image-dimension telemetry

## Goal

Record the dimensions of each screenshot attached to an Amp watch request so future token and cost observations can be tied to the exact input image. This is offline instrumentation work; it does not measure Luna or Astra usage or change provider behavior.

## Implementation

`amp-events.jsonl` event records now use schema version 2 and include `input_image_width_px` and `input_image_height_px`. Both values come from the `WatchFrame` image that `dispatch_frame` writes to `input.png` and attaches to the Amp request. The event's `run_id` continues to identify the saved request directory. `summary.json` remains schema version 1, and historical experiment artifacts are unchanged.

An offline serialization regression test checks the version and both dimensions. The dimensions improve reproducibility but do not by themselves determine billable image tokens; provider detail settings, image processing rules, and returned usage receipts still matter.

## Acceptance and limits

- Event schema version 2 and both image-dimension fields are explicit in serialized JSON.
- Runtime fields are populated from the exact frame passed to `dispatch_frame`.
- No inference, live capture, or action execution is required for this change.
- Luna API authentication remains blocked as recorded in Experiment053; this telemetry work does not unblock it.

## Verification

The focused schema serialization test passed. Root formatting, Clippy, and tests passed (6 unit tests and 3 scaffold tests). Rustfall formatting and MSVC 1.95 offline Clippy passed; its offline tests passed (48 tests). `python tests/archive.py` verified 53 records, 52 dispatches, and 50 completions. The E052 and E053 read-only auditors passed, and `git diff --check` passed. No inference or live capture ran.
