# Experiment 065 — Orbit Chrome Luna transition

E065 used an isolated Chrome app window and a generated local support-ticket page. Capture-only preflight revision 2 produced 28 frames and two gate triggers at frames 1 and 5. The saved images showed `E065-LOCAL-042` as `Pending review`, then `Resolved`, with no actions. Earlier capture attempts either stopped before capture or mistook a page-load redraw for the status change; no provider request was sent on those attempts.

The live watcher captured the same two triggers, but its first Luna response was plain text even though the packet requested JSON. The response correctly said `E065-LOCAL-042` / `Pending review`; Orbit's then-current JSON-only parser rejected it after one completed Codex dispatch. The saved receipt confirms the provider call (3,510 ms receipt, 1,071 ms first text, 1,517 input and 19 output tokens), while the watcher summary reports zero counted dispatches because parsing failed before event accounting. It did not request the changed state. No actions executed, and the receipt-bearing RunId is terminal and was not retried.

The current-rate API-list equivalent for this one failed attempt is $0.0001612 at GPT-6 Luna Standard rates. The receipt has `confirmed_usd: null` and `subscription_units: null`; the estimate is not a Codex subscription charge. Cost per successful workflow is undefined because the workflow failed. See analysis.json (`analysis.json`) and [the E066 parser correction](../experiment-066-2026-12-21-orbit-chrome-luna-plain-text-observation/README.md).

Audit the preserved terminal result without inference:

```powershell
python experiments/rustfall/experiment-065-2026-12-21-orbit-chrome-luna-transition/audit_failed_live.py
```
