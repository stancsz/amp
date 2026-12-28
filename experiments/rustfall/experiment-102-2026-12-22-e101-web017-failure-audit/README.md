# Experiment 102: E101 WEB-017 failure audit

This is a deterministic offline audit of the preserved E101 score run. It
reads only local artifacts; it does not call Orbit, Amp, Ollama, the fixture,
or any UI. The original E101 failure remains unchanged.

## Result

The audit confirms the event and provider response are exactly
`WEB-017 / PENDING`, while the frozen oracle requires `WEB-017 / Pending`.
The one completed local Ollama dispatch used `qwen3.5:4b` with context 2,048.
It proposed and executed zero actions; there were zero dispatch errors and no
dropped, coalesced, or undispatched queue indices. The saved input PNG is byte
identical to both stable capture-only frames from the scored run, with matching
SHA-256 `5e2da2179eb41bed85ab0bf59dd3fc4318f76685d3c8d1982c78d57b5a6f19b2`
and dimensions 1460×1029. The manifest reports no remaining captured Orbit or
Edge processes, no matching profile tokens, no snapshot errors, and a stopped
fixture server; its manifest marks the disposable profile deleted. The runner did not
preserve the result of its optional Edge process-tree termination call, so the
termination method cannot be independently audited. The E101 launch was not
retried.

The runner stopped at the exact-string mismatch before final independent DOM
readback. End-state verification and full task acceptance therefore remain
unverified. This audit does not turn the semantic `Pending` observation into a
pass.

## Reproduction

From the repository root, run:

```powershell
python experiments/rustfall/experiment-102-2026-12-22-e101-web017-failure-audit/audit_e102.py
```

The script checks SHA-256 pins for the task/oracle/protocol, E101 manifest,
Orbit stdout, event and summary, receipt and response files, one-shot marker,
provider input, and both scored capture-only PNGs. It verifies the response,
receipt linkage, dispatch/action/queue counts, cleanup fields, and the missing
final DOM field. It writes `assessment.json` in this folder. A changed pinned
input or failed assertion exits nonzero.

See assessment.json (`assessment.json`) for the check-by-check record and the
[E101 source evidence](../../../docs/research/2026-12-21-orbit-e101-edge-web017-repeat/README.md).
