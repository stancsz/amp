# Offline matched-run preflight

The [preflight](preflight.py) reads the existing GPU-pilot protocol, its nine source hashes and the private prompt manifest. It checks the identical three cases, recorded gold controls, pinned images and 24-call / 120-second limits. Both arms historically used the same repair prompt builder and official SWE-bench grading wrapper. The [scorer](../2026-12-25-dory-issue-confirmation/score_confirmation_v2.py) and [grader](../2026-12-25-dory-issue-confirmation/grade_confirmation.py) are shared across arms.

The historical Qwen identity is rejected by the new pre-grading check. Synthetic tests verify a rejected identity never calls a mock grader, and cover missing metadata, selection and budget changes. The positive fixture is synthetic. The check is a separate research helper and is not wired into the historical runner or scorer. It cannot attest a running server from a caller-supplied identity. A future authorized runner must bind actual loaded model, route and execution receipts to each result before calling a grader.

Run `python -B preflight.py PRIVATE_GPU_PILOT_DIRECTORY` and `python -B test_preflight.py` from this directory. No model, service, container, inference or grading is started. The three cases were already consumed and are not fresh confirmation. No new quality or latency result is implied.

The [runner test](test_runner_cap.py) invokes the historical repair loop with mocked subprocess and Docker calls using the frozen image IDs. An always-list response produces exactly 24 mock calls per arm per case and six budget-exhausted statuses. A synthetic shared-grader report control verifies identical classification. These tests do not exercise a real provider, Docker or official test execution.
