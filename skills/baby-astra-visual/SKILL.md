---
name: baby-astra-visual
description: Prepare a focused screenshot or video contact sheet inspection for disputed UI state, small text, layout or an apparent visual regression.
---

# Preserve the pixels that decide the question

Identify the surface, expected state and one disputed region. Inspect the authorized source locally if possible. If no image is available, request a relevant crop. Never infer desktop behavior from a browser screenshot alone.

For fine text, use an original-resolution crop containing its label and neighboring reference. For layout, preserve the full viewport and scale. Remove unrelated private content without hiding the evidence. If the crop loses context or a character is ambiguous, say what remains unreadable.

Return the region, observable fact and uncertainty. Confirm a proposed change on the same surface at the same scale. For responsive layout also check the affected breakpoint. For video only, read [the N×N grid guide](references/video.md). Pass a reviewed PNG or JPEG via --attach to validate, then to run only if authorized. Request numbered tiles or a precise region. Do not send the original video.

## Offline example

Validate one sanitized packet via `babyastra validate --request -` on stdin if available. Use --provider codex only with an enabled build and explicit authorization for all supplied data. Never use fake output as advice or retry automatically.

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "What additional observation would establish whether the total is clipped?",
  "evidence": [
    "At 390 px the rightmost digit touches the crop edge.",
    "The viewport boundary is outside the crop."
  ],
  "constraints": [
    "Do not guess the digit."
  ],
  "payload": {}
}
```
