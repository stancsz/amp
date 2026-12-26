# Guided runner offline integration

This research-only copy integrates the shared repository-relative guidance and
allowlisted dispatch categories. The command-line entry point refuses live
execution. Use the mocked test runner with a saved pilot directory containing
the frozen inputs.

Run `python -B test_runner.py PILOT_DIR`. The fixtures cover both arms,
invalid-path feedback, atomic syntax rejection and correction, sanitized
failure and identity mismatch, and 24 independent calls per arm per case
(144 fake calls across six groups). No provider, Docker service, or grader is
invoked by the mock. The historical pilot and its protocol are unchanged.

The host check validates path spelling. The container tool independently
validates resolved paths inside the checkout. Test selectors retain their
selector suffix. Generic guidance does not identify the correct file or prove
that either model will use it. Failure categories do not recover a missing
provider cause.
