# Archived taste evidence · baseline

20 December 2026 · Retrospective descriptive analysis · No new model calls

## Available observations

The December 19 initial pilot preserves two answers from `gpt-6.2-astra`, both at low effort and both served by the requested model. They used the same prompt and shipment exception fixture at two image sizes.

| Case | Image | Input tokens | Output tokens | Answer's proposed direction |
|---|---:|---:|---:|---|
| Taste512 | 512 px | 230 | 31 | Bold amber badge for “Held” |
| Taste1280 | 1280 px | 1,163 | 31 | Bold amber badge for “Held” |

The responses agree on one visual treatment across these two renderings. Input token count at 1280 px is 5.06 times the 512 px count (1,163 / 230). Both identify the exception and recommend the same contrast cue. The wording differs slightly: the 512 answer says “dispatchers can quickly distinguish”; the 1280 answer says it “stands out immediately.”

Local inspection of both supplied images shows a single `Held` row, B-321, among `Sent` rows. The 512 px fixture makes the table text and reference especially small. The proposed badge emphasizes status, but the experiment should also check whether dispatchers can accurately read the batch and reference; faster notice of “Held” alone is not enough if the identity is misread. The screenshot provides no evidence about actual accessibility or task performance.

## What this supports

- **Within-fixture consistency:** the suggestion did not change between these two supplied resolutions.
- **Low-cost candidate:** a badge is specific and could be implemented and tested.
- **Useful next experiment:** compare badge designs and no-badge control at matched dimensions, then measure exception detection time and accuracy.

## What it does not support

These are not independent creative cases: they share the same prompt, data, layout and intended task. The results do not show amber is legible, accessible, preferred, faster, or superior to other colors, icons, text weight, placement, or a non-color treatment. No human raters, dispatchers, or task outcomes were recorded. The 1280 px condition also consumes substantially more input tokens, so resolution is confounded with image token load. Agreement is not quality and does not show Luna adopted Astra's judgment.

## Adjacent creative records

The same pilot contains useful output examples, but they answer different questions from taste preference:

| Records | What they show | Why they are not taste scores |
|---|---|---|
| D00/D01, winter coffee ad | Astra 6.3 gives a full scene prompt and a shorter missing instruction; both preserve the blank left third and no-text constraint | No alternate compositions were ranked or generated and no ad was rated |
| D20/D21, Mandarin ballad | Astra 6.3 supplies a fuller arrangement/vocal direction and a concise instruction preserving a restrained chorus | No audio was rendered or heard; wording was not judged by listeners |
| Transfer0/Transfer1, product copy | Luna applies a demonstrated product-line format and removes “leak-resistant,” an unsupported detail | It tests example transfer and constraint following, not aesthetic preference; the findings note repetitive wording |

These records show that “taste” should not be scored from fluent creative prose alone. The evidence needs either a real choice among alternatives or a rendered outcome judged against the audience goal.

Sources: [Taste512 receipt](../2026-12-19-initial-pilot/receipts/Taste512.json), [Taste1280 receipt](../2026-12-19-initial-pilot/receipts/Taste1280.json), and [pilot findings](../2026-12-19-initial-pilot/FINDINGS.md). The two fixture files are preserved in that pilot's `fixtures/visual/` directory.

## Highest-value follow-up

Make four equal-size variants: current control, amber badge with text preserved, a high-contrast non-color label treatment, and icon-plus-label. Randomize and counterbalance presentation. Ask target dispatchers to identify both the held batch and its reference; primary outcomes are both fields correct and time to first fully correct identification. Record status-detection time separately, along with errors, confidence and accessibility needs. Keep Astra's ranking and rationale sealed until the human results are frozen. This separates “Astra repeats a design preference” from “the preference improves the task.”
