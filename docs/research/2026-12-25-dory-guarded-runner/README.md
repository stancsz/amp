# Guarded research runner

`run_guarded.py` is a research-only copy of the frozen pilot runner with a shared pre-finish syntax check. It calls the checker inside the task container on changed Python files. A failed check supplies diagnostics in the next prompt. Two feedback responses are permitted, and all model actions count against the existing 24-call cap. The runner stops without writing a completed manifest if the feedback or action budget is exhausted. The frozen runner remains unchanged.

Run `python -B test_runner.py PILOT_DIRECTORY` to exercise the actual runner loop with mocked dispatch and Docker operations. The test uses temporary Git repositories and runs the trusted checker locally. Both arms receive a syntax error, see feedback and repair it. Additional tests stop at the feedback limit and at 24 actions. No model, Docker service or repository code is executed by this test.

The checker only compiles files. It cannot verify behavior. Integration still requires a newly frozen protocol, appropriate Python versions and separate compute authorization before any live comparison. The copied runner is not approved for live dispatch by this offline test.
