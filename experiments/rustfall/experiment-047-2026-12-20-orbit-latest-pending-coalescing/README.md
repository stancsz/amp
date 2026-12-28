# Experiment047: latest-pending frame coalescing

This test repeats Experiment046's generated invoice-queue task and 12-frame burst with a single pending slot. One request stays in flight. Each newer trigger replaces the pending screenshot and records which frame/status it superseded. The task asks for the current invoice status, so the test checks initial and final status delivery while making intermediate coalescing explicit. No desktop action is enabled.

All five gate triggers were detected. The worker completed frame1 (Pending), then the newest pending frame6 (Needs review). Both reports included INV-731 and $8,240.00 and had no actions. Frames3,4,5 (Approved, Paid, Flagged) were coalesced in turn; the final Needs review state replaced Flagged. No new trigger was rejected by a full queue.

The two calls used3,238 input and69 output tokens, or0.7166 estimated Standard credits. The hypothetical API Standard list equivalent is$0.028664; confirmed USD/subscription units are unavailable. Compared with Experiment046's drop-new run, this used one fewer call and about33.2% fewer estimated credits. Estimated time from watcher start through the final result was12.643s versus14.465s; bridge process time was15.079s versus19.585s. The watcher itself ran5.448s in this run and4.053s in Experiment046, so timing differences are descriptive and do not establish a speed distribution.

This policy fits a current-state snapshot request. It skips intermediate states and must not be used for tasks where every transition matters. A production Orbit scheduler should classify the observation intent and choose between latest-state coalescing and transition-preserving delivery, with the policy and skipped frames visible in evidence.

## Evidence

- Frozen protocol (`frozen-protocol.json`)
- Audited analysis (`analysis.json`)
- Saved watcher events and bridge manifest (`runs/coalesce-attempt-001/`)
- Per-call review and receipt records (`runs/coalesce-attempt-001/amp-runs/`)
- [Drop-new comparison](../experiment-046-2026-12-20-orbit-burst-queue-pressure/README.md)

Both runs used generated screens and one Astra run per arm. They do not establish real-app performance, actual subscription cost, whole-PC energy, or Skydive/Freefall parity.
