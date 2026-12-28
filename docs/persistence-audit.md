# Persistence and recovery audit

The local working changes were compared with upstream main at `708e244d39aa05a302a56d444d33e90277d56f72` and the checkout's existing guides and tools. This is a source comparison, with no live agent or provider runs. The inventory contains 86 same, 63 different, 108 local-only, four removed locally and one absent from both working trees. Compare the baseline Git tree with actual local file contents, including untracked files. Use content hashes for equality and inspect differing files directly. A Git diff alone can omit untracked files.

| Area | Disposition |
| --- | --- |
| Supervision and recovery | The current change carries forward the useful supervision rules. Assess progress against the latest inbound request, preserve healthy workers, bound retries by cause, and verify internal acknowledgments and read back the report in the originating thread before closing. The existing delivery and recovery gates already cover stopping, stale evidence and independent work. |
| Recovery lessons | Defer the optional external lesson store and consultation integration. The local proposal adds a separate executable, private store and trust and version lifecycle. The existing local recovery gate and verification helper provide a deciding check without that dependency. Validate provenance, isolation and counterexamples before adopting persistent lessons. |
| Recovery observations and benchmarks | Defer the standalone observation checker and replay tests. They compare caller-supplied fingerprints and simulated decisions, which cannot establish independent evidence or live speed gains. The existing verification helper already supports timing summaries. Any adoption needs fixtures with independent controls and reproducible dependencies. |
| Delegation audit | Defer session-log parsing and quota enforcement. The local parser and tests occur in duplicate copies, and command classification is heuristic. Logs can contain private material, and an absent ledger cannot establish a count. A future version should use one implementation, sanitized fixtures, explicit unknown states and tests for mixed commands before influencing permissions. |
| Workspace and hooks | Preserve the checkout's non-overwriting scaffold, checkpoint and review gates. The local scaffold changes note headings and omits the review gate, which could weaken acceptance. Keep existing scoped hook and provider controls. Do not import machine-specific probes or broaden automatic dispatch. |
| Scratch probes | Exclude machine-specific inspection scripts. They reference private session data and have no reusable interface or portable test contract. |

These decisions preserve the existing authorization boundary. Any future integration should first reproduce the intended behavior with local sanitized fixtures and verify the unaffected controls.

## Remaining categories

| Area | Disposition |
| --- | --- |
| Providers and routing | The OpenAI API source matches the baseline. The local OpenRouter source removes the optional bounded-trial model, token, body-size and price checks and omits confirmed cost extraction. The local settings source reads the OpenRouter key from the process environment in the placeholder case, bypassing the baseline's configured lookup. The local provider stats omit confirmed cost. Retain baseline routing, credential separation, model matching and the one-request boundary. Offline fixtures cannot establish live provider behavior. |
| Research and experiments | Keep the baseline research record. Local research and experiment additions describe historical trials and proposed capabilities. They do not establish current live performance or authorize runtime changes. Preserve evidence separately and use a new dated record for future experiments. |
| Vendored dependencies | Retain the baseline vendor files. Local removals affect platform-specific compiler support and generated target data. No dependency update or regeneration was requested or verified. |
| Ignore rules | This change ignores .amp/swarm/, .amp/swarm-detached/, .amp/swarm-runtime.*, root .codex/config.toml and GOAL.md, plus the named scratch probe and duplicate quota samples. git check-ignore -v confirms these paths. Keep rules narrow and check tracked status before extending them. |
| Repository and installation guidance | Preserve the existing install safeguards and project instructions. Local edits to setup and overview documents do not justify removing checks or enabling global hooks. Update only descriptions needed for the approved runtime behavior. |
| CI and test changes | Keep the local offline command sequence and existing acceptance checks. Local alternate CI modes and replay benchmarks require separate review of their inputs and failure behavior. Do not dispatch workflows or treat fixture results as live verification. |
