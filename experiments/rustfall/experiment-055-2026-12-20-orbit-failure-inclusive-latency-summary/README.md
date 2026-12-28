# Experiment055: failure-inclusive Amp watch latency summary

## Goal

Keep watch latency reporting useful when an Amp attempt fails or returns a noncompleted status. Before this change, an `amp-watch-window` dispatch error wrote a per-run `failure.json` and returned before writing the final `summary.json`, hiding the batch-level attempt denominator and latency tail.

## Implementation

`summary.json` now uses schema version 2. It separates `amp_attempts`, `amp_attempt_errors`, `amp_noncompleted_results`, and receipt-confirmed `amp_dispatches`. The attempt-wall p50/p95 nearest-rank values include every call to `dispatch_frame`, including calls that return an error. The summary records the sample count. Receipt-elapsed percentiles use only receipt latencies returned in parsed results and report their own sample count.

When the capture worker completes successfully, a dispatch error still leads Orbit to write the per-run `failure.json`, write and print the summary, and then exit with the original error. The failed RunId stays terminal. The wall clock starts before `dispatch_frame`, so it includes saving the attachment, local validation, Amp process work, and any provider wait until the result or error. Capture-worker failures can still exit before a summary because final frame totals are unavailable.

## Verification and limits

Offline tests cover nearest-rank behavior, schema field names, separate attempt and receipt denominators, and a slow failed attempt remaining in the p95 tail. A filesystem test confirms `summary.json` is written before the original dispatch error is returned. Root formatting, Clippy and tests passed (6 unit plus 3 scaffold tests); Rustfall formatting and MSVC 1.95 offline Clippy/tests passed (51 tests). The E052/E053 auditors and `python tests/archive.py` passed; archive totals were 53 records, 52 dispatches and 50 completions. No inference or live window capture ran. The test values are synthetic; this improves measurement plumbing but supplies no new provider latency, task-success, or cost measurement.
