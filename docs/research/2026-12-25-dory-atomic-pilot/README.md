# Atomic edit matched pilot

Three fresh development issues were hash-ranked after excluding recorded prior IDs. All three official gold controls resolved. The frozen protocol binds the inputs, image digests, runner and 24-call per-arm limits. The single pilot stopped on the first Luna dispatch failure. No retry or confirmation was run.

For the first issue, Dory used 24 calls and made no edits. The official grader classified its saved patch as empty. Luna completed 23 calls and failed on call 24 without a served-model receipt or saved patch. The remaining four groups were not started. No paired quality score is available.

AMP call time was 229.366 seconds for Dory and 210.366 seconds for Luna, including the failed call. These totals exclude tool and container time. Dory and Luna had six and twelve repeated action records respectively. The local Dory server reported four configured loops and 53/53 CUDA layers. Remote Luna hardware is unknown. No cost or subscription-unit receipt was available.

`test_runner.py PILOT_DIR` exercises the paired runner with mocked dispatch. `grade_partial.py RUN_DIR NEW_OUTPUT_DIR` validates the saved group without grading unless `--execute-grading` is supplied. `summarize.py RUN_DIR` reads the recorded receipts. The partial grader derives its time bounds from the saved receipts and attestation.
