# Baby Astra | December 19 pilot

Borrow frontier intelligence in its smallest useful form.

## Evidence

52 native ChatGPT Codex trial dispatches, including two HTTP 400s. 50 completed with 16,962 input and 1,287 output tokens, including 345 reported reasoning tokens. Median complete time 2.046 s from adapter invocation, excluding media preparation. One additional local construction error (AUprobe) never dispatched. Advisor reviews are separate. No paid API fallback. Actual charges and subscription units unknown. Results describe synthetic fixtures, one account and single observations per condition.

See [results.csv](results.csv) for answers and timing. Output includes reasoning. See [method](METHODOLOGY.md) for scope.

## Results and limits

- A1 and B00–B21. All seven selections matched the answer key. Missing evidence, no valid answer and a strict retry boundary produced INSUFFICIENT, OTHER and C in both formats. The three label-only calls consumed 43 output tokens versus 55 with reasons. B10 alone used 16 for OTHER versus 15 with a reason. Format controls verbosity, not spend.
- Ctx0/8/20/40. Same correct C at 75, 195, 375 and 675 input tokens. The added content was irrelevant padding. This tests distraction tolerance only. It cannot justify discarding relevant evidence.
- Medium versus low on B00, B20 and D01. Both decisions stayed correct. Total output rose from 60 to 88 tokens, reasoning from 12 to 44. Three pairs cannot establish quality parity. No minimal effort in the local 6.3 capability listing.
- D00–D21. The winter image, guest checkout and Mandarin ballad edits retained the key constraints with 82 combined output tokens versus 218 for rewrites. Elapsed totals 6.042 vs 11.828 s. The checkout edit omits error recovery detail supplied by the rewrite. No downstream generation or blind quality rating.
- Show and Transfer. Luna copied the demonstrated syntax and dropped unsupported claims such as leak resistance. The resulting lamp line was repetitive. No clear general quality win.
- V and NewV. Target B-321 / Q7MX-58, clean control NONE. 6.2 read all four sizes and crop correctly. 6.3 returned Q7M-K58 at 512, correct at 768, 1280 and crop. Both clean controls passed. On 6.3, the crop used 445 input tokens vs 1162 at 1280. Both 6.2 taste prompts suggested highlighting Held with amber. One synthetic layout cannot establish a universal threshold.
- AU3 used the wrong audio wire shape. Correcting to audio_url gave an explicit unsupported-model response on 6.2 (AUurl). AU63 on 6.3 heard the pitch rise and timed a 0.9 s gap at 1.1 s. Joint recovered the independent image and speech keys 83242 and elephant in a single request.
- M0–3. 8 s falling tone, gap 5.0 s reported 4.9. 15 s clean correct. 30 s rising tone, gap 16.0 s reported 14.9. 3 s clean incorrectly reported a gap at 2.7 and a rising tone. Avoid precise timestamps without signal verification.
- M4–7. Detected all three beat entries at 8/15/30 s and the 15 s unchanged control. Descriptions of a snare exceed what the synthesized noise track establishes. M8–11 correctly picked B, D, B, B for octave additions and a clean control. Audio input on the beat task was 224/364/664 tokens. These are generated signals and speech. Natural vocals, emotional critique, stereo and production mix quality remain open.
- mock.py checked missing credentials and oversized packets with zero dispatch, then timeout, incomplete stream, empty output and model mismatch with one mocked transport call each. These are Advisor adapter checks. Custom protocol handling, credential isolation in future Rust code, concurrency and real billing remain unverified.
