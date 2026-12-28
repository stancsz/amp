# E115: Orbit benchmark readiness through E121

## Scope

This is a dated status snapshot of the authorized benchmark: saved and live screen observations, synthetic tasks, all four real applications, and observation/action/verification. It records measured evidence separately from planned capability. E119 adds a current Calculator UIA readback; E121 binds its Clear control; E122 adds targeted bounded inspection and a sequenced current readback/control receipt. None adds inference or input execution.

## Evidence matrix

| Area | Measured evidence | Open outcome |
| --- | --- | --- |
| Edge (`WEB-017`, generated fixture) | E103 live and E114 saved replay each returned exact `WEB-017 / Pending` on byte-identical request and image, with matching offline review fingerprint. One sample per route; different Orbit binaries. | No repeated reliability, live DOM recheck in E114, Resolve action, or independent post-action verification. |
| Calculator (`CALC-102`) | E110 live/saved pair returned exact `102`. E119 read the current `CalculatorResults`. E121 pinned the distinct `clearButton`/Invoke mapping. E122 sequenced three exact `Display is 102` reads around two targeted scans, each finding the same enabled, onscreen Clear button and stable bounds after 88 nodes. | No live action or transition, and no observed `Display is 0` postcondition. E122's cooperative deadline cannot cancel a blocked UIA call. The evidence is not attached to authenticated process creation or trusted run/reset provenance. |
| Notepad (`TEST-042`) | E083 covered separate `TEST-083` window/delegation evidence; the user directed work to continue with Calculator while that Notepad window stayed open. | No isolated TEST-042 TextPattern oracle or matched live/saved observations. |
| VS Code (`BUILD-018`) | Task card exists. | No disposable workspace, independent oracle, or matched live/saved observation. |
| Synthetic | E063 live observation and E076/E104 saved observations exist. E111 verifies one simulated OPEN→RESOLVED transition. E117 checks full synthetic state snapshots after three ordered events, with matching run/reset identity and per-event freshness; it rejects a fourth event, deadline overrun, stale evidence, wrong control/operation, and transient collateral changes. | No matched live/saved transition with independent current UIA/DOM mapping. E111/E117 are offline synthetic verifiers, not real application actions. |
| Action boundary | E116 resolves a trusted action spec; E118 adds typed intent matching; E120 tests the synthetic token policy; E121 binds the Calculator Clear control in a separate source-pinned task catalog; E122 supplies current targeted UIA control evidence. | Native execution remains disabled; production token minting that consumes E122 evidence, authenticated process/run/reset provenance attached to live readback, and independent real-app post-action verification remain open. |
| Skydive / Freefall | No matched current benchmark evidence in this run. | Skydive preflight was skipped at user direction; Freefall is unavailable. Cross-agent accuracy, latency, and cost remain unmeasured. |

E069's preserved offline artifacts and data audit are reproducible, but its exact Orbit/Amp live executable builds were not pinned. E069 used the Codex route, so it is historical Orbit integration evidence and is not directly comparable to the later local Ollama arms. Its frozen full-PNG mismatch remains part of the record.

User-approved scope includes bounded multi-step autonomy. The task-card benchmark proposal sets the numeric limits at no more than three semantic input events and 60 seconds to an independently verified final state. As an additional proposed safety criterion for multi-step trials, require a fresh readback bound to the same target after every event. No route currently has benchmark evidence for this workflow.

## Interpretation

E114 supports a narrow one-case saved/live answer agreement for Edge. It does not establish full route parity or a speed advantage: sample size is one per arm, the Orbit binaries differ, and E114 did not re-read the live page. E113 left E112's earlier Calculator UIA result historical; E119 later restored a current readback of that window, and E121 identified the Clear control. Neither result changes E110's one-pair model result or establishes Calculator action success.

No evidence supports a comparative Orbit-versus-Skydive/Freefall winner, real-app action success, or independently checked real-app postconditions. Observation coverage and action coverage must stay separate in future scorecards.

## Next 20/80 step

E116 threads the typed catalog-resolved action spec into the dormant boundary. E117 verifies three synthetic events with fresh readback after each, no more than three events, and a 60-second deadline. E118 binds typed model intent. E119 restores a current Calculator display readback, and E121 now binds the separate `clearButton` control from two matching scans. E120's token remains test-only. Next, implement authenticated process-instance and trusted run/reset providers and mint tokens from current `TaskReadbackEvidence` plus separate action-control evidence. Then add a post-action readback and keep the live input gate closed until the full path is verified. E117/E118/E120 are synthetic policy evidence; E119/E121 are read-only live UIA evidence.

## Sources

- [E069 live integration experiment](../../../experiments/rustfall/experiment-069-2026-12-21-orbit-shared-live-watch-luna/README.md)
- [E103 Edge live observation](../2026-12-21-orbit-e103-edge-web017-repeat/README.md)
- [E110 Calculator matched pair](../../../experiments/rustfall/experiment-110-2026-12-22-calc102-exact-value-prompt/README.md)
- [E112 freshness evidence](../2026-12-22-orbit-e112-task-verify-freshness/README.md)
- [E113 Calculator UIA preflight](../2026-12-22-orbit-e113-calculator-clear-uia-preflight/README.md)
- [E114 Edge saved replay](../2026-12-22-orbit-e114-edge-web017-saved-replay/README.md)
- [E111 offline synthetic transition verifier](../../../experiments/rustfall/experiment-111-2026-12-22-synthetic-control-transition/README.md)
- [Four real-app task cards](../2026-12-21-orbit-real-app-task-cards/README.md)
- [E099 offline audit of E069 image evidence](../../../experiments/rustfall/experiment-099-2026-12-21-e069-frozen-image-acceptance-audit/README.md)
- [E083 Notepad observation evidence](../../../experiments/rustfall/experiment-083-2026-12-21-notepad-test083-observation/README.md)
- [E063 live synthetic holdout](../../../experiments/rustfall/experiment-063-2026-12-21-orbit-live-30-task-holdout/README.md)
- [E076 saved synthetic observations](../../../experiments/rustfall/experiment-076-2026-12-21-support09-matched-observation-pack/README.md)
- [E104 saved trusted-task observation](../2026-12-22-orbit-e104-trusted-task-observation/README.md)
- [E116 trusted action spec resolution](../2026-12-22-orbit-e116-trusted-action-spec/README.md)
- [E117 bounded synthetic sequence](../../../experiments/rustfall/experiment-117-2026-12-22-bounded-synthetic-sequence/README.md)
- [E118 typed action-intent binding](../2026-12-22-orbit-e118-action-intent-binding/README.md)
- [E119 current Calculator readback](../../../experiments/rustfall/experiment-119-2026-12-22-calc102-current-readback/README.md)
- [E120 precondition token policy](../2026-12-22-orbit-e120-precondition-token-policy/README.md)
- [E121 Calculator Clear control discovery](../../../experiments/rustfall/experiment-121-2026-12-22-calc102-uia-clear-control-discovery/README.md)
- [E122 targeted bounded Clear inspection](../../../experiments/rustfall/experiment-122-2026-12-22-bounded-calc102-clear-inspection/README.md)
- [E097 route readiness review](../2026-12-21-orbit-e097-benchmark-readiness-review/README.md)
- [Route benchmark protocol](../2026-12-21-orbit-route-benchmark-protocol/README.md)
