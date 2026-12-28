# E103 Edge WEB-017 capitalization check

**E103 was scored once.** An initial no-dispatch preflight failed on an Edge identity/geometry check and cleaned up. After adding separate probe diagnostics, a second no-dispatch preflight passed. E101 returned `WEB-017 / PENDING` and failed the exact comparison; its attempt remains spent. E103 is a separate preregistered observation with task ID `obs-e103-web017-01`.

The task (`active-task.json`) adds one instruction to the E101 prompt.

> Preserve the visible capitalization of the status exactly without normalization.

The oracle (`oracle.json`) still requires `WEB-017 / Pending`. The protocol (`frozen-protocol.json`) keeps E101's fixture, binary pins, local Ollama model, capture settings and 60-second deadline through final readback. Allow one scored launch, one dispatch and no input. Keep the spent marker on failure or uncertainty.

The runner (`run_e103.py`) guards Orbit process creation and attempts final DOM, fixture events and requests before checking any scored exit code or response. A process creation failure is recorded as not started but still performs the final readback and remains failed. A failed DOM read still preserves server evidence. On timeout, a diagnostic DOM read has a two-second Playwright timeout after the settling interval. Late evidence cannot change a failed score. It records any tree termination report separately from exit verification and checks that the disposable profile path is absent after removal. Missing or late oracle evidence cannot qualify as a pass.

The scored run used one local Ollama dispatch. Orbit returned exact `WEB-017 / Pending` in 7,342 ms from task start (5,366 ms receipt latency). The saved provider input matches the stable capture-only PNG byte-for-byte (1460×1029; SHA-256 `c765a14686c6aa26c600e9e559f36e5f9dbc798c4d26b164517787df79d25163`). Independent final DOM remained `WEB-017 / Pending`; fixture events, proposed actions, cautions and executed actions were all zero. No deadline was exceeded; Orbit and Edge process cleanup were verified, the unique Edge profile was deleted and the fixture server stopped. This is one observation after adding a capitalization instruction, not a reliability estimate, saved/live parity result or action-and-verification trial. With one changed-prompt trial, the result does not establish that the added instruction caused the corrected capitalization.

[E106](../2026-12-22-orbit-e106-e103-offline-review-replay/README.md) re-ran local `validate --review` on this saved request and input image. The original review fingerprint and prepared dimensions reproduced exactly without provider dispatch. This confirms saved input preparation only; it is not an inference replay or saved/live parity result.

The first preflight failed before capture with a combined Edge identity/geometry error; it recorded zero dispatches/events and cleaned up. The runner now reports process liveness, window identity, client dimensions and probe errors separately. Static checks verified syntax, task and fixture hashes, unchanged oracle and route, binary pins, prompt difference and readback ordering. The runner SHA-256 is `9dd36caee46da7de4c1661b8cd4b5c1693d82b0881a5515e5e36fdf6c63ab031`.




