# Lightweight Antigravity CLI agent

## Finding

Google documents custom CLI agents with `excludeDefaultComponents: true` to omit default system sections and tools. This works with the existing signed-in CLI in a temporary workspace in the following live samples. It does not require SDK credentials or changing global settings.

Create `.agents/agents/amp-light.md` in a dedicated temporary workspace:

~~~yaml
---
name: amp-light
description: Answer a supplied question.
mainAgent: true
subagent: false
model: inherit
excludeDefaultComponents: true
tools: []
---
Answer only the supplied question. Do not use tools.
~~~

Run `agy --no-server --sandbox --mode plan --disable-slash-commands --output-format stream-json --model gemini-4-neon-xhigh --agent amp-light --print-timeout 120s --print "Return exact option ID only. Choose the even number: A=4, B=7."` from that workspace. Keep fresh sessions. Validate the init agent and model and result status. The init event still listed 60 tool names, so the list alone cannot certify tool isolation. Verify effective tool behavior before relying on isolation.

## Live samples

| Mode | Input | Output including thinking | Time |
| --- | ---: | ---: | ---: |
| Default Neon Low, clean workspace | 21,033 | 25 | 6.3s |
| Custom agent Neon Low | 688 | 19 | 5.9s |
| Custom agent Neon XHigh | 704 | 51 | 7.4s |
| Previous AMP default Neon XHigh | 21,137 | 870 | 12.6s |

Single samples with differing prompts and effort. XHigh custom response correctly selected A. Approximate input reduction 96.7% relative to the previous AMP sample. No general upper bound established.

## API-equivalent estimates

Google standard Neon API pricing is $3/M input, $15/M output including thoughts, $0.15/M cached input. Applying those rates to reported usage, assuming no cache:

- Default XHigh 21,137 input + 870 output = $0.076461/request, $76.46 per 1,000.
- Custom XHigh 704 input + 51 output = $0.002877/request, $2.88 per 1,000.
- Custom Low 688 input + 19 output = $0.002349/request, $2.35 per 1,000.
- A 1,000 input + 100 output budget would cost $0.0045/request.

These are illustrative API-equivalent costs. Subscription quota usage and AI credit charges cannot be derived exactly from these numbers. Google describes baseline quota as capacity-dependent and credit overages separately. Cache hits and different service tiers alter estimates.

## Integration

AMP can create an isolated per-run or managed dedicated directory with this agent definition and pass `--agent amp-light` with the current CLI adapter. Ensure the workspace is outside the repo, validate agent/model, retain timeout/output limits, clean only AMP-owned temporary files and test fallback behavior. Do not silently fall back to the expensive default agent. A prompt with realistic AMP context needs another measured test. No production code changed in this research.

Sources

- https://antigravity.google/docs/subagents/
- https://antigravity.google/docs/cli/commands/agents/
- https://aistudio.google.com/docs/pricing#gemini-4-neon
- https://antigravity.google/docs/plans/

## Integrated AMP verification

The integrated Windows adapter completed a reviewed live decision with the existing CLI login, `gemini-4-neon-xhigh`, and `amp-light`. It selected A as expected. The receipt reported 811 input tokens, 4,094 output tokens, 4,092 thinking tokens, 34.5 seconds, and no cached tokens. Receipt ID `020ef9bd55d12c5bbb88fc5aa24ee800`.

This larger thinking count illustrates the variability of XHigh. At standard API rates this sample is approximately $0.06384, assuming no cache. A 100-token output cap would reject the result after generation. The CLI does not guarantee a hard total-token or single-inference limit. The live test was run manually outside CI.

For AMP consumers, configure both advisor tiers as described in [Providers](../../reference/PROVIDERS.md). Each caller must use `--provider advisor` and the intended `--tier routine` or `--tier strong`. Host agents such as Codex keep their own model and credentials. Routing their AMP consultations does not change their host model.
