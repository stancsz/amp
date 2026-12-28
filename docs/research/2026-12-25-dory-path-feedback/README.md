# Dory repository path feedback

This development comparison tests whether suggestions drawn from existing tracked files help agents recover from missing paths. The baseline and feedback tools otherwise share the same issue, action budget, AMP prompt and runtime. Both Dory and Luna receive each tool variant. No reference patches, hidden tests or grader results enter the agent context.

## Protocol and results

[The frozen protocol](protocol.json) records selection, pinned images, source hashes, gold-control results and limits. Four hash-ranked issues were selected from distinct repositories, excluding previously consumed cases. Three passed official isolated gold grading. Requests was excluded before inference because its gold tests failed with network disabled and reported connection errors. The pytest gold run was repeated after a Windows encoding failure, with UTF-8 enabled.

The official grades and metrics (local evidence: `results.json`) show Dory resolved 0/3 with either tool. Feedback reduced missing-file reads from 27 to 14, repeated actions from 57 to 44 and tool errors from 31 to 22. Full-task wall time increased from 168.9 to 180.7 seconds. All 14 missing-file reads in the feedback condition received suggestions. See missing-read counts (local evidence: `missing-reads.json`).

Luna resolved 2/3 with either tool. The baseline had one failed dispatch, which was not retried. Baseline and feedback used 60 and 72 calls and 578.0 and 756.7 seconds of full-task wall time respectively. Official grading reported no errors. Empty patches count as unresolved. Times include tool and container overhead and exclude grading.

The intervention reduced observed Dory loops without improving repair quality in this small development sample. It does not justify another confirmation run or a parity claim. The earlier [15-case confirmation](../2026-12-25-dory-issue-confirmation/README.md) remains consumed and unchanged.

## Reproduction

Use the pinned public SWE-bench Verified dataset and image digests in the protocol. The selection script reads only dataset metadata. Keep prompts, gold patches, generated patches, receipts and full traces in private local storage. The official isolated Windows grader is described in the [confirmation guide](../2026-12-25-dory-issue-confirmation/README.md).

Run `python -B test_path_tool.py` for offline filesystem tests. The runner requires an explicit `--execute` and a privately built AMP executable and local Dory runtime. It refuses to retry partial conditions. Use `score.py prepare PRIVATE` to replay completed packets and create private predictions, then grade each condition with unique run IDs as specified in the scoring script. Use `score.py summarize PRIVATE` for the official results and `missing_reads.py PRIVATE` for the post-run diagnostic. Never perform model inference in CI.
