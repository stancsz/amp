# Offline guidance fixtures

These research helpers do not run models or alter the frozen pilot. The dispatch
category copies only explicitly allowlisted status and code values. Unknown
values and all provider text are discarded. The path helper offers identical
repository-relative guidance to either arm and rejects unsafe paths. It does
not rewrite paths or establish whether a suggested file exists.

Run `python -B test_guidance.py` and `python -B test_budget.py` from this
directory. The symlink escape test may skip when Windows does not grant symlink
creation. The budget test checks the existing shared guard independently for
each arm. These helpers are not integrated into a live runner and do not
establish model quality or the cause of the historical provider failure.
