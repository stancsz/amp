---
name: baby-astra-audio
description: Prepare a listening check for one disputed sound, onset, transition or short passage in authorized audio.
---

# Isolate a listening question

Name the event and the comparison that would change the edit. Use an authorized local excerpt. Start around eight seconds for a known event or fifteen across a transition. Include both sides and keep the source offset. Widen only when needed. If you cannot hear the clip, request observations or suitable access and avoid claims about its sound.

Compare at matched playback levels. Separate audible observations from explanations. Translate clip-relative times back to source time and verify exact edit points in a waveform editor. Avoid judging a full arrangement from a short clip.

Return the time range, observation, confidence and one reversible A/B check. Use --attach with a reviewed 16-bit PCM WAV excerpt up to 15 seconds. Validate locally first. For a combined question add one image and state the alignment. Do not transmit audio without authorization.

## Offline example

Validate one sanitized packet via `babyastra validate --request -` on stdin if available. Use --provider codex only with an enabled build and explicit authorization for all supplied data. Never use fake output as advice or retry automatically.

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "What local comparison would distinguish a cut artifact from a drum transient?",
  "evidence": [
    "The editor reports a click near 4.2 s in an excerpt starting at 30 s."
  ],
  "constraints": [
    "Treat the timing as approximate."
  ],
  "payload": {}
}
```
