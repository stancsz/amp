# Syntax feedback guard prototype

The research guard compiles changed Python files without importing or executing them. The same functions serve both arms. The caller supplies changed paths and calls `action()` once per model action, including finish. A rejected finish returns bounded diagnostics for the next action. After two feedback responses it blocks an invalid finish. The existing 24-action limit includes rejected finishes and allows no additional calls.

Run `python -B replay.py PILOT_DIRECTORY` using the saved private pilot. The reconstructed pytest hunk fails with an unmatched parenthesis for Dory and passes for Luna. Both SymPy hunks pass. Synthetic controls exercise path traversal, missing and oversized files, feedback limits, call limits and compilation without execution.

The replay uses synthetic function wrappers around saved hunks. It does not compile complete historical files. The official grader independently observed the pytest syntax error. Integration would need a trustworthy changed-file inventory, repository-local path handling and the appropriate Python version. A passing compile cannot establish behavior, test success or compatibility with every target Python version. Feedback could consume remaining actions without improving a repair. No model inference or production integration was performed.
