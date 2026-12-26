# GPU-attested Dory coding pilot

This development pilot compares Dory and Luna through the same experimental AMP build, baseline repository tools and call budget. It uses three new SWE-bench Verified issues. It cannot establish general parity.

## Runtime evidence

The [protocol](protocol.json) records the pinned binary and model hashes, selected issues, gold controls and limits. Verbose startup reported CUDA0 on an RTX 5070 Ti, 37/37 layers offloaded, a CUDA0 KV buffer of 1152 MiB and Flash Attention enabled. The server PID appeared in nvidia-smi. WDDM did not report per-process GPU memory. This attestation applies to this run only. Earlier runs lack equivalent offload evidence.

The [instrumented transport](transport_attested.py) preserves the original request and adds route, response model, request digest and timing records. The server response identifies the pinned GGUF. The Luna adapter uses the Codex HTTPS response endpoint and records the model from the completed response. Remote hardware placement is unavailable.

## Method

Selection uses a hash rank within pytest, SymPy and Sphinx, excluding previously recorded issues. Run selection against the repository snapshot before this folder was created. Each selected gold patch resolved under the isolated official grader before inference. Both arms receive the same issue and base checkout, 24 actions and a 120-second per-call timeout. Containers have no network or host credential mounts. Reference patches and hidden tests stay with the separate grader.

## Reproduction

Use the pinned SWE-bench dataset and images. Keep prompts, patches, raw logs and provider receipts in private local storage. The [confirmation runner](../2026-12-25-dory-issue-confirmation/confirmation.py) accepts this protocol and requires explicit execution. It refuses partial runs. The [official grader wrapper](../2026-12-25-dory-issue-confirmation/grade_confirmation.py) requires AMP_SWE_IMAGES and distinct run IDs for each arm. Use the [scorer](../2026-12-25-dory-issue-confirmation/score_confirmation_v2.py) to replay packets and prepare predictions. Run `python -B verify_attestation.py PRIVATE` after the owned server has stopped and logs are complete. Never run live inference in CI.

## Results

Official grades and paired metrics (local evidence: `results.json`) show zero resolved issues out of three for each arm. Dory produced three empty patches. Luna produced two empty patches and one unresolved patch. The grader reported no errors. Luna had one incomplete dispatch with no served model and its partial work was retained.

Dory made 52 calls, with 37 repeated actions and 38 tool errors. Luna made 68 calls, with 32 repeats and 30 tool errors. The respective AMP call times totaled 113.548 and 849.130 seconds. Full task wall times totaled 126.536 and 862.549 seconds. Different call counts and the incomplete dispatch confound direct speed comparisons.

Equal zero scores provide little evidence of comparable repair quality. The conservative paired lower bound is -70.8 percentage points. The pilot does not establish parity.

## Verification limits

Runtime evidence (local evidence: `runtime-evidence.json`) records the observed placement and private evidence hashes. Every Dory response named the pinned model and used the recorded loopback route. The same server process appeared in all 221 GPU samples, with a sample within 2.533 seconds of each response. The startup log reports model and KV placement. These observations do not measure per-request GPU kernel utilization. Luna's completed receipts identify the served model, but remote device placement remains unavailable.

The [attestation check](verify_attestation.py) verifies receipt counts, models, routes and sample timing. The [scorer](../2026-12-25-dory-issue-confirmation/score_confirmation_v2.py) verifies packet and patch hashes before grading. The two arms used separate official grading run IDs.
