# Dory issue-conditioned repository retrieval

This development study compares the existing AMP repair scaffold with a version that supplies bounded repository search results before the first action. Both models receive the same retrieved context for each issue and retain the same tools and 24-call budget.

## Method

[The protocol](protocol.json) freezes source hashes, image digests, runtime fingerprints, selection and gold controls. Four fresh hash-ranked issues were selected after excluding consumed cases. Three passed official isolated gold grading. Matplotlib was excluded before inference because the pytest-rerunfailures plugin could not resolve localhost in the network-isolated container.

Retrieval ranks tracked Python files up to 128 KiB using BM25 with path tokens weighted threefold. It returns at most three 42-line windows, each capped at 2,800 characters. It reads the issue statement and base checkout only. The same context was verified for both model arms against preflight (local evidence: `preflight.json`). Reference patches and hidden tests remain with the separate official grader.

## Results

Official grades and metrics (local evidence: `results.json`) show Dory resolved 1/3 with either scaffold. Missing-file reads remained 24. Repeats fell from 50 to 41 and full-task wall time from 193.1 to 181.9 seconds, but retrieval had one failed dispatch and only 63 calls versus 72. The timing and repeat differences therefore include unequal completed work.

Luna resolved 1/3 with either scaffold. Baseline had one failed dispatch and retrieval had two. Their respective wall times were 492.6 and 393.6 seconds, with 50 and 46 calls. Failed dispatches were not retried. Official grading reported no errors, and partial patches were graded. Empty patches count as unresolved. Missing-read counts (local evidence: `missing-reads.json`) come from the recorded tool results.

This three-case development study shows no repair-quality gain. No new confirmation is justified by these results. The earlier [confirmation](../2026-12-25-dory-issue-confirmation/README.md) remains consumed and unchanged.

## Reproduction

Use the pinned public SWE-bench Verified dataset and images. Keep full prompts, patches, retrieval snippets and traces in private local storage. The [confirmation guide](../2026-12-25-dory-issue-confirmation/README.md) describes the isolated official Windows grader.

Run `python -B test_retrieve.py` for offline tests. The runner requires explicit `--execute` and refuses to retry partial conditions. Run `score.py prepare PRIVATE` to replay packets and create private predictions, then grade each condition with the distinct run IDs in `score.py`. Run `score.py summarize PRIVATE`, `missing_reads.py PRIVATE` and `verify.py PRIVATE` for read-only checks. Never run live inference in CI.
