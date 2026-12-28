# Preserve the pixels that decide the question

Consult when competing readings would change the fix. Skip advice when the original pixels resolve the question.

Identify the surface, expected state and one disputed region. Inspect the authorized source locally if possible. If no image is available, request a relevant crop. Never infer desktop behavior from a browser screenshot alone.

For fine text, use an original-resolution crop containing its label and neighboring reference. For layout, preserve the full viewport and scale. Remove unrelated private content without hiding the evidence. If the crop loses context or a character is ambiguous, say what remains unreadable.

Return the region, observable fact and uncertainty. Confirm a proposed change on the same surface at the same scale. For responsive layout also check the affected breakpoint. For video, apply [the N×N grid guide](video.md). Pass a reviewed PNG or JPEG via --attach to validate, then to run only if authorized. Request numbered tiles or a precise region. Do not send the original video.

## Offline example

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Objective: Verify whether the total is clipped at 390 px.\nProposed approach: Inspect a capture that includes the viewport boundary.\nUnresolved question: What additional observation would establish whether the total is clipped?",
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
