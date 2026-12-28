# Saved patch syntax analysis

The official pytest grade failed before test collection. The Dory patch closes the `len` call twice, producing an unmatched parenthesis in `src/_pytest/compat.py`. The Luna patch uses identity comparison and parses. Its official target test passed. Both SymPy patches were byte-identical and passed official grading.

The Dory pytest trace records a failed replacement followed by a successful replacement, three subsequent reads and finish. Those reads did not validate Python syntax. The SymPy Dory trace finished after one successful replacement and a read. The observed difference is a specific syntax failure, with no evidence that syntax checking alone would close the broader quality gap.

The smallest testable change is a shared compile check for modified Python files before accepting finish. Return diagnostics to the agent within the existing action budget. Compile without importing or executing code. A valid but incorrect edit still passes this check. The counterexample is a syntactically valid equality comparison that raises when an array-like value is compared with a sentinel.

Run `python -B replay.py PILOT_DIRECTORY` against the private saved pilot. This offline replay reconstructs only the pytest function hunk in a synthetic wrapper. It detects the observed unmatched parenthesis and accepts the Luna hunk. The official grader provides the full-file failure evidence. The replay cannot measure whether either model would repair the error after receiving feedback.
