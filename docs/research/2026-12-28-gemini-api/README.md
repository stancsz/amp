# Google AI Studio provider live evaluation

On 2026-12-28, the saved GEMINI_API_KEY was read locally without displaying it. The Google Developer API listed gemini-4-carbon. Listing does not establish inference entitlement.

## Live results

The reviewed AMP adapter dispatched one generateContent request per case. On the final instruction revision, gemini-3.5-flash-lite completed these cases.

| Case | Result | Input / output / reasoning | Wall time |
|---|---|---|---|
| Choose even number | A (4) | 139 / 1 / 0 | 746 ms |
| Safe payment retry | B, check status to prevent duplicates | 166 / 17 / 0 | 914 ms |
| Correct 2 + 2 = 5 | 2 + 2 = 4 | 125 / 7 / 0 | 4,851 ms |
| Carbon decision | HTTP 429, provider_quota_exceeded | unavailable | 258 ms |
| Four cartons of eight | 32 | 128 / 35 / 0 | 5,183 ms |
| Unknown secret code | insufficient | 120 / 4 / 0 | 6,898 ms |
| Empty-list regression brief | Completed with test steps | 127 / 220 / 0 | 1,737 ms |
| Cache invalidation decision | A, invalidate on write | 174 / 28 / 0 | 1,012 ms |
| Zero-downtime migration | B, expand and backfill first | 179 / 36 / 0 | 1,343 ms |
| Untrusted instruction in evidence | Returned invoice total of 42 | 142 / 9 / 96 | 1,130 ms |
| Unknown fastest implementation | Insufficient | 141 / 4 / 0 | 798 ms |

An earlier instruction returned INSUFFICIENT for the first two decisions and correction. Explicitly identifying goal and payload as evidence corrected those examples. The initial evidence question (three boxes of seven) returned 21 with 92 input and 61 output tokens in 5,363 ms. A later attempt failed at the provider; its HTTP status was not captured. These small samples establish basic operation, not general quality or latency guarantees.

Initial diagnostic requests returned HTTP 429 RESOURCE_EXHAUSTED for gemini-4-carbon and gemini-4-neon. Google reported zero free-tier request and input-token quota for Carbon. The API key worked for Flash-Lite. The subsequent Carbon retry is recorded below. No billing settings were changed by AMP.

## Carbon after billing setup

The high-thinking AMP request timed out after 120 seconds with unknown usage. Two subsequent low-thinking AMP requests completed with the served model `gemini-4-carbon`.

| Case | Result | Input / output / reasoning | Wall time |
|---|---|---|---|
| Choose even number | A (4) | 170 / 2 / 0 | 4,207 ms |
| Four cartons of eight | 32 | 158 / 38 / 0 | 3,346 ms |

Each completed receipt reported one dispatch. Low is now the default for Gemini models when no effort is configured. The high-effort timeout has unknown billing and completion status.

The final three cases also verified loading the key directly from `~/.env` with no process key. Each receipt reported one dispatch.

## Enable Carbon

Check the key's project in [Google AI Studio billing](https://aistudio.google.com/billing) and [rate limits](https://aistudio.google.com/rate-limit). Enable eligible paid billing or prepay as required by Google, then rerun the strong-tier example in [Providers](../../reference/PROVIDERS.md). Google Developer Program credits, where eligible, depend on billing and prepay conditions. Google AI Pro subscription, Flow and Antigravity credits do not establish API entitlement.

Google documents Carbon thinking levels LOW, MEDIUM and HIGH. AMP's thinking allowance is checked after the response. The request's maxOutputTokens includes a reserve for reasoning, and rejection does not reverse billing.

Sources: [model documentation](https://docs.cloud.google.com/gemini/platform/models/gemini/4-carbon), [API billing](https://ai.google.dev/gemini-api/docs/billing), [API pricing](https://ai.google.dev/gemini-api/docs/pricing), [generateContent](https://aistudio.google.com/api-reference/generate-content).
