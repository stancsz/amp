# Experiment 010 · dry-run preview overhead

This is a CPU/client-path measurement using the matched 20 saved Experiment 005 plans (`qwen4b-results.jsonl` and `qwen08b-retry-results.jsonl`). The earlier `qwen08b-results.jsonl` is an empty refused-run file; it is not the matched sample. The runner verifies case IDs before proceeding, launches the Rustfall preview command for each model, writes 40 previews, and measures process wall time. It makes zero model calls and executes zero desktop actions, so it is safe to run while a separate GPU workload is active.

The timing boundary includes Rustfall process launch, image and plan reads, dry-run annotation, PNG encoding, and file write. It excludes screenshot capture, planner inference, Astra review, voice, and desktop input. It measures a simple client operation rather than full desktop-task latency.

## Observed

Forty saved-plan previews completed with zero model calls and zero desktop actions. The 4B plan arm had 139.433 ms p50 and 166.039 ms p95; the 0.8B arm had 106.302 ms p50 and 146.840 ms p95. The per-case preview wall-to-source-inference median ratios were 13.00% and 16.88%. Those ratios compare different operation boundaries (preview includes its process startup and PNG write; the saved inference field times the model request only), so they are context, not a direct speed-up estimate.

The Luna handoff now has a combined `analyze-preview` command intended to avoid a second Rust process launch and a second image read. That expected saving has not been measured yet because the shared GPU workload has repeatedly refused the guarded full-model run.

Run from the repository root:

```powershell
python experiments/rustfall/experiment-010-preview-overhead/benchmark_preview.py `
  experiments/rustfall/target/debug/rustfall.exe
```

The runner refuses to overwrite its output folder. It records per-case latencies, output file sizes, summary percentiles, the related source model-inference times, and explicit zero model/action counts. This comparison estimates whether local Rust client work is material relative to the saved model timings; it does not compare Rustfall with Freefall or Skydive end to end.
