# Experiment089: E069 content ROI shadow audit

Status: preregistered offline comparison of already saved E069 PNGs. No browser, provider, model, input or screen capture is used.

## Frozen pairs

- Pending review: `capture-preflight-002/trigger-frame-0001.png` vs `live-luna-001/amp-runs/e069-chrome-1-1797842133579-f0001/input.png`.
- Resolved: `capture-preflight-002/trigger-frame-0003.png` vs `live-luna-001/amp-runs/e069-chrome-1-1797842133579-f0004/input.png`.
- Content ROI: all RGB pixels with y >= 45, excluding the Chrome titlebar bbox previously audited in E069.

## Acceptance

Both same-state content ROIs are exactly equal; Pending vs Resolved content ROI differs; original full PNG hashes remain unequal and E069 strict byte-identity acceptance remains failed. Zero provider calls and actions.

## Result

All checks passed. Both same-state screenshot pairs are exactly equal below y=45; the Pending and Resolved page ROIs differ. Each full PNG hash remains different, so E069's frozen strict byte-identity acceptance remains failed. This derived audit used zero provider calls and zero actions. It explains the observed mismatch as titlebar-only noise for these pairs; it does not repair or replace the original E069 protocol result. See result.json (`result.json`).
