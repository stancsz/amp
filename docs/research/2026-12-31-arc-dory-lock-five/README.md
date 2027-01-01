# Dory 4B on ARC with the selected operation locked

The [schema experiment](../2026-12-31-arc-dory-schema/README.md) improved action acceptance in a small fixture. This follow-up asked whether that improvement translated into repository repairs on the [same five issues](../2026-12-31-arc-dory-4b/README.md). We observed **zero repairs in either arm across the three usable pairs**. The experiment cannot establish equivalence or a five-issue success rate.

## What changed

Dory selected an operation through AMP `decide` and supplied its parameters through `prompt`. The original arm allowed the shared operation list in the parameter schema. The locked arm allowed only the operation already selected. Both used the same local Dory 4B BF16 model, four loops, Vulkan, pinned task images, tools, paired seeds and alternating order. The lock was implemented in the experiment adapter. Production AMP was unchanged.

Each attempt had ceilings of 24 model calls and 1,200 seconds. We attempted ten slots once, charging 228 reservations including two without matching receipts. The other 226 matched recorded dispatches. Eight final diffs were available, all empty.

## Exclusions fixed before running the final three pairs

- **pydicom-863** returned two empty patches. Across both arms, seven list and four read operations failed in subprocesses. An isolated reproduction on its Python 3.6.13 image raised AttributeError at the helper's use of `Path.is_relative_to` for both operations. Original stderr was unavailable. All four other images passed both probes.
- **pvlib-1224** reached the receipt guard in each arm around 1,202 seconds. Both servers logged cancellation near the deadline. Neither final receipt nor final diff was saved. The failing receipt field is unknown. Neither missing patch was scored or replaced.

The final three pairs used an amended protocol. Both arms required at least 270 seconds left before starting a step that could require two calls. Otherwise the runner saved the current diff. Offline checks covered 269.999, 270 and 270.001 seconds and diff capture. All six runs finalized, three at the call budget and three at the time cutoff. All 136 calls had verified identities.

## Independent scoring

QA verified redacted case records, images, unique IDs and patch hashes without the arm map. The five offline evaluation scripts matched the original scripts byte for byte. Five reference patches passed and five inert baseline controls failed as expected. Empty predictions count as unresolved. The six official evaluation reports for the amended runs used inert baseline substitutes because there was no model patch to apply. QA froze the grades before the arm join.

## Three amended pairs

| Issue | Calls, original / locked | Successful tools | Failed tools | Resolved |
| --- | ---: | ---: | ---: | --- |
| pvlib-1154 | 23 / 22 | 4 / 3 | 1 / 2 | Neither |
| pvlib-1395 | 22 / 22 | 6 / 6 | 1 / 3 | Neither |
| sqlfluff-905 | 23 / 24 | 3 / 8 | 1 / 1 | Neither |

| Measure | Original | Locked |
| --- | ---: | ---: |
| Model calls | 68 | 68 |
| Decision errors / decisions | 2 / 35 | 8 / 38 |
| Wrong operation / parameter attempts | 12 / 33 | 0 / 30 |
| Invalid fields flagged | 3 | 0 |
| Successful tools / parameter attempts | 13 / 33 | 17 / 30 |
| Failed tools / parameter attempts | 3 / 33 | 6 / 30 |
| Other unsuccessful parameter attempts | 17 | 7 |
| Edits or finish selections | 0 | 0 |
| Input / generated tokens | 128,567 / 18,408 | 141,782 / 18,467 |
| Total elapsed seconds | 2,847.5 | 2,926.4 |

Operation and field flags can overlap other errors. Every selected action was list, read or search. The locked arm gained four successful tool calls overall, with five extra on sqlfluff alone. It also recorded five directory-as-file errors versus two in the original arm. Each arm recorded one missing file. These small, dependent samples support a narrow observation about operation consistency. They give no evidence of improved issue resolution.

## Proposed next test

Keep the lock fixed. Compare the current controller against one that remembers verified file paths and asks for a specific edit hypothesis after repeated exploration. Preserve the option to request more evidence. Measure the first valid edit, the final diff and independent test success separately. Before another live run, exercise read and edit on every pinned image and verify final diff capture near the deadline.

## ARC evidence identifiers

Eight unique grades joined the private maps. Payload reconstruction matched 204 hashes across the initial and amended batches and 22 in the intervening stopped batch. The following SHA-256 digests identify retained ARC files.

| Artifact | SHA-256 |
| --- | --- |
| Initial controls | 2b3527e5222f5dc87c19ea069e0c16ba8b2fc72678e563d1612f13e00c1716d7 |
| Seven-slot continuation | 9d6bd846c15bea053e6cab1058c34d487c6b03dc975e2a974afdf0a61a10d16e |
| Six-slot amendment | c35655faf32a5df2bd556eaf6e2b0e7d7db85e8939a0b2da626ae3837a568425 |
| QA controls | 17f99d65ac52a8fdbabe502cdf756627bd9fa23c17611bd78d43c0bcf1359766 |
| Excluded pydicom grades | 4cd94780ac3b1cf841e5b4489c94e397892768491e2f9beb7a9f5f6c87d9a6a1 |
| Amended blind manifest | 6c66663ced8d7641944b00ad2f05606b65156ff2d0484adcd1cd0a5cec96779d |
| Amended blind grades | ca0133a33130079fc7d5305349d3cfbb31fec29b61c4b41d4b12c14c6b3f9ca7 |
| Joined results | 61d3a6d2c62d2af082fa12de0c1899945ff119b97789bd4a49b8bf05167fc646 |
