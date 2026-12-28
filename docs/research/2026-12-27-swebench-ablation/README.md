# SWE-bench Dory AMP ablation

This research harness compares Dory with AMP against direct Dory on matched
development issues. The frozen protocol limits each arm to 24 calls per case
and 30 cases. It records identity, GPU placement, dispatch reservations and
official grading evidence. Frozen inputs and run artifacts remain local.

The initial run did not produce a defensible quality comparison. One dispatch
was rejected before upstream and one Windows GPU request timed out. The later
single-request Linux timing experiment is documented in
[the timing report](../2026-12-26-dory-timing/README.md). No parity or AMP
contribution claim follows from that test.

The Python modules and tests here support the timing experiment and the
research harness. Live commands require separately authorized compute and
locally provisioned artifacts. Do not run live inference as part of CI.

## Local prerequisites

The frozen historical exclusion inventory and official dataset are provisioned
locally for selection. The confirmation protocol is intentionally excluded
from this PR. Runtime model weights, private traces and grading artifacts are
also excluded. Offline unit tests can be run from this directory with
`python -B -m unittest discover -p "test_*.py"`. Hardware-dependent tests
may skip when their local artifacts are unavailable.
