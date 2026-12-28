# Experiment 069 â€” Orbit shared live watcher Luna path

## Question

Does the refactored Orbit live target-window watcher use the shared Amp Up dispatch boundary and preserve the bounded two-state Luna flow?

## Frozen design

A new local-only Chrome fixture displays `E069-LOCAL-044` as Pending review, then changes once to Resolved after eight seconds. Capture-only preflight and the live run each use a fresh temporary Chrome profile. The watcher uses a 250ms interval, latest-state queue, 28-frame hard maximum, and stop-after-two-dispatches limit. No input is sent to the app; returned actions remain suppressed.

The live route uses an already-installed Codex-enabled Amp binary with model `gpt-6-luna`. Do not retry a dispatched RunId. The protocol and run IDs are frozen before any provider call.

## Audited outcome

The initial capture-only preflight was blank and is preserved. A retry verified the fixture DOM and captured Pending review at frame 1 and Resolved at frame 3 without provider calls. Its runner raised during late Playwright cleanup after saving the images; the exact temporary Chrome process tree was terminated, leaving zero profile-owned Chrome processes. A stale temporary profile directory remains and is recorded in runner-attempts.json (`runner-attempts.json`).

The live watcher exited 0 after 15 of 28 frames and two completed, non-synthetic `gpt-6-luna` receipts. The answers correctly matched `E069-LOCAL-044` / Pending review and `E069-LOCAL-044` / Resolved. There were zero attempt errors, incomplete responses, dropped, coalesced or undispatched triggers, proposed actions, or executed actions. Profile cleanup reported zero processes. Per call, observed receipt latency was 2.533 s and 2.704 s, first text 1.250 s and 1.373 s, and Amp process wall 2.553 s and 2.725 s. Each call used 1,615 input and 19 output tokens. Confirmed USD and subscription units were null.

### Frozen acceptance result

The byte-identical image check failed. Both corresponding preflight and live screenshots are 1460×1029. Their page pixels from y=45 downward are identical, while pixel differences are confined to `[0,2,1460,45]` in the Chrome title bar. Both PNG hashes differ. Visual inspection confirms each state and the live answers match the visible ticket. This is useful integration evidence, but it is a failed full-protocol pass under the frozen acceptance criteria.

The source-linked independent audit is analysis.json (`analysis.json`). The experiment index and research memo treat E069 as completed with this acceptance gap. Do not retry either dispatched RunId. The result is one synthetic read-only workflow, not a real-app cost, stable speed, safety, or Skydive/Freefall parity claim.

[Experiment099](../experiment-099-2026-12-21-e069-frozen-image-acceptance-audit/README.md) independently rechecks the preserved PNG hashes, titlebar-excluded RGB ROI, and event-to-input lineage without provider or UI calls. It keeps E069's frozen byte-identity failure unchanged.
