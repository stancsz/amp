# Atomic Python replacement experiment

The research tool compiles the proposed complete Python file before writing a replacement. Invalid candidates leave the file unchanged and return a bounded diagnostic. The same tool is used for both arms. The copied runner retains the existing action cap and finish checks.

Run `python -B test_atomic.py` for local controls and `python -B test_runner.py PILOT_DIR` for the actual runner with mocked model dispatch and temporary Git repositories. The latter verified six groups and 24 fake calls. Both arms saw the rejected edit, read the unchanged file and completed a valid correction.

Run `python -B replay.py GUARDED_RUN_DIR` for the recorded-edit replay. The first invalid edit was rejected, and subsequent recorded edits no longer matched the unchanged file. This cannot predict how the model would respond to the changed state.

The guard can reject legitimate changes that require temporarily invalid syntax across multiple edits. The control demonstrates a valid combined replacement. It also rejects edits to an already invalid file until a single replacement restores valid syntax. It does not check semantics. No live inference or production changes were made.
