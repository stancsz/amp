> Archived proposal · Superseded by the [AMP implementation plan](../TODO.md). Original checkboxes and decisions are historical.

# OpenAI API first for AMP advisors

Proposed · 2026-12-31 · Planning only

AMP should use the OpenAI API by default for both routine and strong advisors. Only an absent `OPENAI_API_KEY` should select the Codex subscription automatically. Choose once before dispatch. A failed API request must never trigger a subscription request.

## Where behavior diverges today

- [Tier settings](../../src/settings.rs) default to Codex. [Profile resolution](../../src/config.rs) can skip tier loading for an explicit model. [Dispatch and review](../../src/main.rs) have separate provider handling.
- [Astra release](../../skills/amp/scripts/astra_release.py) forces Codex and checks for a Codex receipt. Changing the tier default alone would leave this path unchanged.
- [The API provider](../../src/openai_api.rs) reads the process environment. [Build features](../../Cargo.toml) enable the two providers separately. The [current setup guide](../../README.md) requires manual provider and model configuration.

## Proposed routing contract

Apply this table only to authorized automatic AMP advisor calls. Keep offline validation offline. Do not change the hosting Codex session, enable live calls for commands that lack a provider, or modify credentials during setup.

| State at selection | Expected behavior | Maximum live requests |
| --- | --- | ---: |
| Key present and locally valid, with or without Codex login | Use the fixed OpenAI Responses endpoint. API billing applies. Do not read Codex auth. | 1 |
| Key absent and subscription available | Use Codex. Preserve the requested model and effort. | 1 |
| Key absent and no usable subscription | Explain how to set the key or sign in to Codex. | 0 |
| Variable present but empty, malformed or unreadable | Report a configuration error. Do not switch billing sources. | 0 |
| Selected provider missing from build, unsupported model or conflicting endpoint | Report the specific setup problem. | 0 |
| API rejects the key, hits quota or rate limits, times out or returns a service error | Return the API error with sensitive details removed. No retry or switch. | 1 |
| Route changes between review and execution | Reject the stale review before sending. Require a fresh review for the new route. | 0 |

**Confirmed override policy.** Honor intentional CLI and tier provider selections before applying the automatic rules above. An explicit Codex selection uses the subscription even when `OPENAI_API_KEY` is set. An explicit API selection without a key fails.

Remove AMP-generated Codex pins from default paths. Show existing pins and their source so users can opt into automatic selection without silently rewriting their settings. Keep the process environment as the sole source of the OpenAI key. A tier-specific key or a key found only in a file does not count.

## Implementation TODO

- [ ] **1. Capture the differences offline.** Extend [tier tests](../../tests/tiers.py) with isolated home directories, synthetic credentials and fake transports. Cover every row for both tiers, plus explicit providers, model-only reviews and the Astra helper. Assert route, reason, credential reads and attempted sends. Reproduce the two Codex defaults before editing.
- [ ] **2. Centralize selection.** In settings and config, separate explicit choices from automatic defaults. Use the same key-presence and format rules as API preparation. Resolve a supported tier model when no model is supplied. Reject unsupported choices without substituting another model. Keep credentials out of profiles and logs. Verify key-only setup works for both tiers without extra provider flags.
- [ ] **3. Align inspection, review and dispatch.** Make `amp config resolve`, `validate --review` and the corresponding live advisor command agree on provider, model and billing source. Expose a safe reason such as “key absent” or “explicit tier setting”. Bind the effective provider and endpoint to the [review fingerprint](../../src/review.rs), including model-only calls. Test adding and removing a key after review. Preserve one-use markers and the one-request limit.
- [ ] **4. Migrate AMP-owned callers.** Replace the Astra helper’s fixed provider with the reviewed route. Check the receipt against that exact provider, model and dispatch count. Reject mismatched receipts. Check active setup scripts, skill examples and wrappers for other implicit pins. Leave historical evidence and intentional provider-specific examples intact. Verify the installed helper matches the checkout.
- [ ] **5. Ship both routes together.** Check the standard live installation enables both features. Keep minimal builds supported and report missing capabilities without falling back. Update [CLI help](../../src/help.rs), setup and README with key-present, key-absent and explicitly pinned examples, billing implications and how to clear old pins. Confirm both tier previews work offline and never display secrets.
- [ ] **6. Verify before rollout.** Run the routing matrix, existing offline checks and a negative control for custom endpoints. Neither OpenAI nor subscription credentials may reach a custom endpoint. Verify no extra network probes, no live CI calls and no duplicate dispatch after failure. Record results by entry point and build. Keep all boxes open until evidence exists.

## End-to-end acceptance

With both credentials available and no overrides, preview a strong advisor call, review an Astra selection and execute it against a fake transport. All three must identify OpenAI API and the receipt must show one dispatch. Simulate a 429 and confirm zero Codex calls. In a fresh request remove the variable, repeat the flow and expect one Codex dispatch. Repeat with the routine tier. Neither flow may change the user's settings.

With both credentials available, test an explicit Codex CLI selection and a Codex tier setting separately. For each, verify the override source, one Codex dispatch and zero OpenAI API calls. Confirm the other tier stays on the API and a fresh request without the override returns to the API.

If any route disagrees, a secret appears in output or a second request occurs, stop rollout. Restore the previous binary and helper together, preserve user settings and receipts, and never replay a pending request automatically.
