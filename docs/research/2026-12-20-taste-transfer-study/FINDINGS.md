# Development run findings

## Follow-up Astra audit

Four additional Astra calls reviewed three binding outputs each (+33% over 12 references) in binding-review-001. Copy cleared. Audio lacked signal and mix evidence, onboarding omitted the reason for an explicit button mapping, and visual results lacked proof of viewport and metadata visibility. Hold those three batches. A held batch can contain good individual answers. Only two initial choices differed and ordinary advice also resolved both. We observed no incremental advantage for mandatory wording. These unblinded text reviews included alternative outputs and cannot establish rendered quality or replace independent ratings.

## Original sample

Run `bible-dev-002` completed the 12-case development split on 2026-12-20 with non-synthetic Codex receipts. The served models matched the pinned profiles: `gpt-6.3-astra` and `gpt-6-luna`. It made 12 Astra baseline calls, 12 solo Luna calls, and 36 randomized Luna follow-up calls (60 total). Every receipt recorded one dispatch. There were 58 completed responses, one Luna abstention, and one Luna insufficient response; both non-completed responses were in the principle-card condition. Neither was retried.

| Condition | Astra option match | Completed responses | Other outcomes |
| --- | ---: | ---: | --- |
| Solo | 10/12 | 12/12 | None |
| Advice | 12/12 | 12/12 | None |
| Binding | 12/12 | 12/12 | None |
| Principle card | 7/10 completed (7/12 overall) | 10/12 | 1 abstained, 1 insufficient |

These are descriptive counts from one development sample. Advice and binding gave Luna Astra’s exact option in every case, but this only shows compliance under these prompts. It does not show Luna’s internal taste changed. The principle-card condition scored lower and had two non-choices; criterion application and rationale fidelity have not yet received the planned blinded review. The four principle cards were written by the study operator from the Astra baseline rationales and are not independently reviewed.

The run has no audience ratings. The 48-case bank has not yet passed two independent blinded case reviews, and the stimuli have not been rendered for audience evaluation. Do not treat these counts as held-out estimates or as evidence that a production delivery gate is enforced. Raw requests, responses, receipts and schedules remain in the ignored run directory `runs/bible-dev-002/` for audit.
