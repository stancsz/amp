# Experiment099: E069 frozen-image acceptance audit

Status: completed as a deterministic offline artifact audit. No provider inference, browser, UI action, or screen capture was used.

## Scope

E099 preserves E069's frozen full-PNG byte-identity failure and separately recomputes the RGB content ROI result. It pins the E069 frozen protocol, independent E069 analysis, both preflight captures, both corresponding live provider inputs, the live event and summary, and E089's prior ROI result. The audit compares the actual file bytes directly, checks event RunId/frame lineage, and does not interpret an ROI pass as a repair of E069's original acceptance.

## Result

Both preflight/live same-state pairs remain different as full PNGs. For both pairs, RGB pixels from y=45 to the image bottom are exactly equal. The Pending review and Resolved ROIs differ. Each preflight capture maps to its same-state provider input through the recorded E069 event RunId and frame index. This is capture-to-input lineage, not a separate saved-image route versus live route model comparison.

The pinned source hashes and per-pair checks are in `assessment.json` (`assessment.json`). E099 does not alter E069's failed result or E089's separate ROI result.

## Reproduce

```powershell
python experiments/rustfall/experiment-099-2026-12-21-e069-frozen-image-acceptance-audit/audit_e069_frozen_images.py
```

The audit exits nonzero if any pinned input hash or expected lineage/comparison outcome changes.

## Limits

This verifies preserved images and event lineage only. It makes no new route, reliability, or Orbit/Skydive/Freefall parity claim.
