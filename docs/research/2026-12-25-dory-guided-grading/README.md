# Guided pilot grading

`grade_guided.py` pins the guided protocol SHA and verifies its frozen
source files, inputs, image map, case order and limits. Each group passes
the existing run-bound identity, receipt and patch gate before predictions
are created. Full mode requires all six groups. Partial mode requires an
explicit list of unavailable case/arm pairs and reports paired cases
separately. Missing outputs are never graded as failed repairs.

Run `python -B test_guided.py` for offline mock tests. Validation alone uses
`python -B grade_guided.py --manifest PRIVATE/manifest.json --output NEW_DIR`.
Actual grading additionally requires `--execute-grading` and separate
authorization. Partial mode additionally requires `--partial`. A new output
directory is mandatory for grading.

This wrapper trusts the capture records as the existing gate does. It cannot
independently authenticate those records or prove live GPU placement. No
guided model outputs or live grades were produced by this change.
