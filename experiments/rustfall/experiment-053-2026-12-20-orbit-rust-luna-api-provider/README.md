# Experiment053: direct API Luna route in Orbit

## Frozen protocol

See frozen-protocol.json (`frozen-protocol.json`). This smoke reuses the generated invoice status task from Experiment052, but sends it through a new explicit `openai-api` Amp provider and the fixed OpenAI Responses endpoint. The provider reads only `OPENAI_API_KEY`; Codex sign-in remains separate. One selected HWND, one frame, one request, and zero desktop actions are allowed. A fresh run ID and exclusive one-shot marker are required.

The API profile asks for `gpt-6-luna` at low effort, a 600-token output cap, and the existing short synthetic observation. The cap follows the Amp `prompt_tokens` field because the observation request uses the `prompt` operation. The local `context_profile` value is retained for comparison metadata; the API provider does not claim to enforce a 2,048-token context window. Request validation happens before dispatch. An interrupted or uncertain response is terminal for that run ID.

## Result

The API-only Amp build advertised `openai-api`, resolved the frozen Luna profile, and passed its offline provider tests. The isolated Rust watcher captured one generated invoice frame and locally validated the exact request and image. Attempt `luna-api-001` then made one direct provider dispatch and ended with `provider_failure`; its receipt has `dispatch_count: 1` but no served model, token counts, or usage values. Preserve its one-shot marker and do not retry it.

A separate authenticated `GET /v1/models/gpt-6-luna` returned HTTP401. The key value and response body were not saved. This confirms the configured `OPENAI_API_KEY` is rejected by the API, so E053 has no Luna task result and no provider usage estimate. The provider code now maps future HTTP401 responses to the sanitized `provider_authentication_failed` code; the historical E053 response remains unchanged. After the key is corrected in the local environment, use a new frozen run and RunId. See provider-auth-check.json (`provider-auth-check.json`) and audit_attempt.py (`audit_attempt.py`).

## Cost interpretation

The current Standard API rate for GPT-6 Luna is $0.10 per million input tokens and $0.50 per million output tokens. At E052's observed 1,612 input tokens, a Luna request with the E053 600-token cap would cost an estimated $0.0004612 for model tokens. Under the same input-count assumption, 2 calls at the cap estimate $0.0009224 and 3 estimate $0.0013836.

The API request uses `detail: high` for this read-only invoice/status observation. OpenAI recommends high detail when exact original coordinates are not required and original detail for coordinate-sensitive computer use; low detail does not always use fewer tokens than high. A future action profile must use original detail where supported and remeasure input cost. [OpenAI image-input guidance](https://developers.openai.com/api/docs/guides/images-vision).

Freefall's pinned 30-call fixture has 26 successes and a raw estimated model-spend total of $0.03577 across all attempts, including failed attempts. That is $0.00119233 per attempted run and $0.00137577 per successful run; its table rounds the first figure to $0.0012/task. Its report method defines value by total estimated spend divided by successful runs. Against that success-normalized figure, one or two capped Luna calls are 33.5% and 67.0%; three are 100.6%. A single call could generate up to 2,429 output tokens at the same 1,612 input count before the estimate reaches Freefall's fixture spend per success. The Orbit scenario has no observed direct-API task-success rate, so these percentages compare model spend only. The source snapshot and arithmetic are preserved in cost-sensitivity.json (`cost-sensitivity.json`) and checked by the read-only audit_attempt.py (`audit_attempt.py`).

This is still a cost-bound scenario, not observed Luna usage or an apples-to-apples task result. E053 returned HTTP401 with no Luna tokens. Luna may tokenize the prompt/image differently; multiple calls may have different or growing input, and the calculation excludes local compute, capture, retries, provider overhead, taxes, and task failures. Freefall's source data is project-reported and covers only its fixture tasks and limited safety subset. Actual API charges require provider billing records. API billing is separate from ChatGPT/Codex usage. See [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) and [API key setup](https://developers.openai.com/api/docs/quickstart).
