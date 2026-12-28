# Isolate a listening question

Consult when competing explanations would change the edit. Skip advice when a matched local comparison resolves it.

Name the event and the comparison that would change the edit. Use an authorized local excerpt. Start around eight seconds for a known event or fifteen across a transition. Include both sides and keep the source offset. Widen only when needed. If you cannot hear the clip, request observations or suitable access and avoid claims about its sound.

Compare at matched playback levels. Separate audible observations from explanations. Translate clip-relative times back to source time and verify exact edit points in a waveform editor. Avoid judging a full arrangement from a short clip.

Return the time range, observation, confidence and one reversible A/B check. Use --attach with a reviewed 16-bit PCM WAV excerpt up to 15 seconds. Validate locally first. For a combined question add one image and state the alignment. Do not transmit audio without authorization.

## Offline example

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Objective: Identify the source of the click near 4.2 s.\nProposed approach: Compare the cut against the uncut drum passage.\nUnresolved question: Which local comparison distinguishes a cut artifact from a drum transient?",
  "evidence": [
    "The editor reports a click near 4.2 s in an excerpt starting at 30 s."
  ],
  "constraints": [
    "Treat the timing as approximate."
  ],
  "payload": {}
}
```
