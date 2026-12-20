# Astra–Luna Taste Transfer Study

This directory stages the authorized 240-call study. Development uses 12 cases for 60 calls. Held-out evaluation uses 36 cases for 180 calls after independent case review and freeze.

## Corrected call sequence

Collect one Astra reference and one solo Luna choice for each case. Copy that frozen Luna choice into the three separate follow-up records. Then run advice, binding, and binding-card conditions in a seeded, balanced order. This uses 48 Astra calls and 192 Luna calls overall, while ensuring that Astra advice cannot alter the recorded solo choice.

The Astra reference request contains only the prompt row and its options. It asks Astra to choose one option and name its audience criterion. Luna solo requests contain only the prompt row. Advice and binding requests receive Astra's choice and rationale. Binding-card requests receive a principle derived from the baseline case rationale in the same cluster, with the selected option omitted. A researcher must review and freeze principle cards before held-out runs.

## Run

Build the current CLI first. The reviewed Codex path requires an explicit supported model, a fresh validation hash, and one exclusive `--once` marker per request.

```powershell
cargo build --offline --locked
python docs/research/2026-12-20-taste-transfer-study/experiment_runner.py --phase baseline --split development --run-id bible-dev-001 --seed 20261220
# Review the cluster-level cards and save bible-dev-001/principle-cards.json under the run directory.
python docs/research/2026-12-20-taste-transfer-study/experiment_runner.py --phase interventions --split development --run-id bible-dev-001 --seed 20261220
```

The runner uses `gpt-6.3-astra` and `gpt-6-luna` at medium effort with the same context, answer, and prompt limits. It writes to `docs/research/2026-12-20-taste-transfer-study/runs/<run-id>/` and refuses to overwrite an existing run. Each request is validated immediately before its single dispatch. No retries occur. An uncertain or lost dispatch leaves its marker in place and the run stops for reconciliation.

Use `--provider fake` only for plumbing checks. Synthetic responses are never study evidence. No live inference runs in CI.

## Evidence and scoring

Each completed call saves its exact request, structured response, and receipt. `raw-results.jsonl` keeps the solo choice, Astra baseline, intervention response, condition, case, and file references. It does not label criterion correctness or rationale fidelity. Two blinded reviewers score those fields under the frozen rubric before `score_transfer.py` is used. Audience preference remains missing until target participants rate rendered stimuli.

Development results may change prompts, options, principles, or scoring instructions. They are not included in held-out estimates. Before held-out inference, obtain two independent blinded case reviews, render the audience-facing stimuli, resolve disagreements, freeze hashes and scoring, and record the held-out schedule seed.

## Limits

This measures behavior under isolated prompts. A perfect binding score does not show Luna's hidden preference changed. The local gate prototype still needs a trusted delivery host that captures Astra's response and blocks artifact release on failure.
