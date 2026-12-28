# What Astra's archived creative outputs suggest

20 December 2026 · Retrospective descriptive analysis · No new model calls

## Scope

This profile extracts optional creative choices from the December 19 pilot's preserved receipts. It separates details required by the prompt from details Astra added. Repeated outputs within one underlying fixture or brief count as consistency checks, not independent replications. No output was rendered, produced, or rated by an audience unless the receipt says otherwise.

## Archive-wide evidence screen

The preserved result table has 53 rows: 50 completed responses, two dispatched HTTP 400 failures, and one local construction failure that did not dispatch. Only `Taste512` and `Taste1280` directly ask Astra for a specific visual improvement without prescribing the treatment. They are the same synthetic shipment fixture rendered at two resolutions, so this is one creative choice with a resolution-consistency check, not two independent taste observations.

The six `D00`–`D21` responses rewrite or shorten three briefs whose goals already prescribe the direction: a winter ad with copy space, accessible guest checkout, and an intimate restrained ballad. `Show` explicitly asks for concrete, low-hype product copy. Those seven completed responses show constraint following and elaboration under instructions; they do not independently establish Astra's default preferences. The other 41 completed responses test answer selection, robustness, visual/audio perception or related capabilities, rather than preference among viable creative alternatives. The two `Transfer` receipts are Luna outputs, not Astra taste evidence.

This classification narrows the defensible profile: the archive offers one directly observed Astra visual preference, with no independent creative choices in other domains. A broad style profile needs fresh, counterbalanced choices across cases and domains before it can be treated as stable.

## Adjacent decision-judgment evidence (not aesthetic taste)

Two other archived studies add context about judgment, but neither validates creative taste. In the [30-task R1/R2 study](../2026-12-19-r12/README.md), a four-part rubric scored correctness, completeness, usability and format. The score for the independent-Astra answer set varied by judge:

| Domain | Astra judge | Luna judge |
|---|---:|---:|
| Engineering | 60/60 | 52/60 |
| Research | 50/50 | 50/50 |
| Product | 49/50 | 44/50 |
| UI | 50/50 | 44/50 |
| Writing | 40/40 | 37/40 |
| Operations | 48/50 | 43/50 |
| Total | 297/300 | 270/300 |

The 27-point gap is evaluator disagreement, not an audience preference result. Both judges belong to evaluated model families, so the gap may include evaluator preference. It warns against treating Astra's judgment as an objective quality measure. `python replay.py` in the R1/R2 folder reproduces the totals and domain rows.

In the [64-assignment decision-ownership study](../2026-12-20-ownership64/FINDINGS.md), valid discriminating-test results were 4/8 when test design returned to Luna and 1/8 under full Astra direction on the same eight coding tasks. This measures compatibility with selected upstream tests, not aesthetic judgment, and the sample is small and task-specific. It supports measuring transfer by decision type instead of assuming Astra should own every judgment.

Together these studies distinguish three claims: Astra can be made the binding creative authority by policy; whether its choices are better for an audience remains untested; and decision ownership can have different effects across task types.

## Evidence ledger

| Receipt(s) | Prompt constraints | Astra-added direction | What can be inferred |
|---|---|---|---|
| [Taste512](../2026-12-19-initial-pilot/receipts/Taste512.json), [Taste1280](../2026-12-19-initial-pilot/receipts/Taste1280.json) · gpt-6.2-astra | Dispatchers should spot exceptions quickly; give one specific visual improvement | Bold amber badge on `Held` | Same treatment at two resolutions of one synthetic shipment layout. Consistency within that fixture only. |
| [D00](../2026-12-19-initial-pilot/receipts/D00.json) · gpt-6.3-astra | Winter coffee ad; no text; keep left third blank for copy | Put steaming mug on right third; rustic wood; morning light; scarf and snowy window; warm amber against cool winter blue; shallow depth of field | Astra chose a clear right-side focal cluster, copy space and warm/cool palette. One unrendered prompt; no outcome rating. |
| [D01](../2026-12-19-initial-pilot/receipts/D01.json) · gpt-6.3-astra | Same winter ad goal and blank-left/no-text constraint; one missing instruction | Cup on right by frosted window; left third softly lit and uncluttered | Repeats the right-side subject and negative space in a shorter format. Same brief, not a second project or audience test. |
| [D20](../2026-12-19-initial-pilot/receipts/D20.json) · gpt-6.3-astra | Intimate Mandarin ballad; restrained chorus; no artist references | Soft piano, delicate acoustic guitar and strings; warm breathy vocals; slow sparse arrangement; gentle melodic lift; quiet, longing ending | Astra fills in instrumentation, vocal tone and arc. The prompt already specified intimacy and restraint; these aren't independent evidence for those preferences. No audio was rendered. |
| [D21](../2026-12-19-initial-pilot/receipts/D21.json) · gpt-6.3-astra | Same ballad brief; one missing instruction | Soft close-mic Mandarin delivery; deepen chorus without raising volume | Consistent with intimacy and restraint on the same brief, not a listener-rated result. |
| [Show](../2026-12-19-initial-pilot/receipts/Show.json) · gpt-6.3-astra | Product line under 15 words; lead with concrete use; avoid hype | “Sip your morning coffee from this ceramic mug.” | Follows all requested copy constraints. Since the style is instructed, this does not reveal an independent Astra preference. |

## Provisional profile

The archived completions offer a few candidates to test:

- For a visible exception, Astra selected a compact, high-salience treatment (bold amber badge).
- In a winter-ad prompt, Astra chose a right-side subject, protected copy space on the left, and paired warm amber with cool blues.
- In a ballad prompt that requested intimacy and restraint, Astra added sparse instrumentation, a controlled chorus lift and a quiet ending.
- In short product copy, Astra followed concrete, low-hype wording when explicitly requested.

The first two pattern claims each come from one underlying brief. The ballad details come from one brief with two answer formats. These are hypotheses about Astra's response style, not stable model traits, objective design principles, or evidence of better audience outcomes. Do not make them defaults without fresh cases.

## How to test the profile

Freeze new, unrelated cases where each candidate criterion competes with a plausible alternative: status badge vs position/typography; subject-right vs centered composition; restrained vs dramatic chorus; concrete vs playful copy. Ask Astra to select and state the intended audience criterion, then obtain blind target-audience ratings and task outcomes. Test the criterion on a lookalike where it should not apply. Score Luna's initial choice, final adoption, rationale, misuse, audience outcome and justified override separately. This distinguishes Astra's repeatable taste from prompt following and useful outcomes.

## Limits

The archive has no independent Luna-versus-Astra creative choices, no blind audience ratings for these outputs, and no rendered image/audio for D00/D20. Its strongest repeated choice is the amber badge across two resolutions of one fixture. Nothing here establishes internal preference replacement or general taste superiority.
