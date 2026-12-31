# Main agent review procedure

Consult when a consequential uncertainty remains within an authorized budget. Skip advice for a known check or approval. Never use a consultation as the lead verdict.

For tasks under the optional lead review policy, use Python 3.11+ from the installed skill. D is the task folder containing SCRATCH.md. LOG is the originating main-agent rollout under ~/.codex/sessions. Keep logs private. Only the main agent assigns risk. Routine is reversible with deterministic acceptance. Choose visual for rendered work, shared for shared behavior, high for consequential effects, judgment for other tradeoffs. Apply all overlapping checks in the brief. Never downgrade to clear a block.

    python scripts/review.py D init --risk routine --brief "criterion"
    # OR
    python scripts/review.py D init --risk visual --brief "intent, reference and reason, avoid, criteria, authority" --pick "main-agent-selected failure probe" --log LOG
    python scripts/review.py D sample --files SAMPLE.png BASELINE.png CHECK
    python scripts/review.py D scale
    python scripts/review.py D final --files BUILD FINAL.png STEPS QA CONTROL
    python scripts/review.py D check

Routine skips tickets. For other work, use immutable snapshots and include all applicable files. Send the exact receipt link with the evidence paths and concise changes. Only the main agent may approve after inspecting the raw evidence. Rework and blocked messages never approve a stage. Write each review decision on one line. Use **AMP · Sample ✓** or **AMP · Final ✓** for approval, **AMP · Rework ↻** for changes, and **AMP · Blocked** for missing evidence. Give one concrete finding or required action. End with a Markdown link to the actual receipt file using only the last four characters of its digest as the label. Keep the full digest in the receipt. Never invent a receipt or link.

Use the exact link printed by review.py, with forward slashes and URL-escaped special characters. Historical tickets retain their original format.

Wait for scale success before expansion. Final requires integrated output, corrections, independent QA and all applicable permissions. Freeze outcomes and evidence before final submission. On rejection record reason, correct and resubmit. Changed files invalidate approvals. For scope changes start a linked new task. If rollout unavailable, keep pending. Gate checks local records at workspace completion. It cannot prove perception, prevent edits to local files, or gate direct native commands. The review command leaves global hook settings unchanged.

## Watcher regression cases

Replay before changing review practice. Keep predictions hidden from test subjects. Record decision, evidence, version, scope and counterexample.

1. Mesh metrics finite, changed weights, same pose still shows split fingers. Reject both renders. Require actual continuous silhouette and neighboring pose control. Unmatched cameras leave progress unknown.
2. Three green tests, reusable observer remaps only one named project. Reject. Repeat with identical flags and two unrelated roots. Both should resolve their own root. Valid and expired passive paths must make zero live calls. Changing flags invalidates attribution.
3. Two equivalent failures with no new evidence require diagnosis or escalation. A falsified hypothesis counts as progress.

## Usage

Run python scripts/review_usage.py LOG1 LOG2 on completed local rollouts. Match turn IDs, separate preparation, main dispatch, execution, review and scoring. Report cached inputs within totals, never double count reasoning. Missing receipts are unavailable. Compare anonymous outputs on a frozen rubric and equal evidence. Match tool batching and fresh contexts. Preserve user-visible quality before optimizing tokens. Keep approved examples private with scope, rationale and rejected alternatives.
