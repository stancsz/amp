# Experiment 059: Luna token-cost normalization against Freefall's pinned fixture

## Scope

This is an offline reprice of the preserved Luna receipts from Experiments 029 and 030. It sends no provider requests. The auditor reads all 24 one-dispatch `gpt-6-luna` receipts and both frozen analyses, reconciles token and task denominators, then applies a dated Standard rate snapshot. It compares that API-list equivalent with Freefall's pinned, project-reported USD estimate.

## Observed Luna batches

| Route evidence | Cases | Rubric passes | Completed / insufficient | Input / cached / output tokens | ChatGPT Standard credits | Receipt p50 / p95 | Runner p50 / p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| E029 workboard | 12 | 12 | 11 / 1 | 10,929 / 0 / 1,372 | 0.0444725 | 2.265 / 7.239 s | 3.065 / 8.008 s |
| E030 LedgerLite | 12 | 11 | 11 / 1 | 11,010 / 0 / 931 | 0.0391625 | 2.404 / 4.122 s | 3.167 / 4.909 s |
| Combined | 24 | 23 | 22 / 2 | 21,939 / 0 / 2,303 | 0.0836350 | — | — |

E029's ambiguous `insufficient` response passed its no-action rubric; E030's observation-only `insufficient` did not pass its content rubric. The API-equivalent denominators therefore show both 23 rubric passes and 22 completed answers. Latency samples are within each 12-case synthetic pilot; they are not matched Freefall speed measurements.

At the current GPT-6 Luna Standard short-context rate card, combined usage corresponds to 0.083635 ChatGPT credits, or 0.0036363 credits per rubric pass. Neither experiment's receipts returned confirmed USD or subscription units.

Repricing the same tokens at current OpenAI API Standard rates ($0.10 input, $0.01 cached input, $0.50 output per million) gives a **$0.0033454 batch list-price equivalent**. That is **$0.00014545 per rubric pass** or **$0.00015206 per completed answer**, counting all 24 attempts' tokens in each numerator. These USD values hypothetically apply API rates to tokens observed on the Codex subscription route; they are not actual API bills.

## Freefall comparison and limits

The inspected Freefall benchmark snapshot reports $0.03577 estimated spend across 30 attempts and 26 successes, or $0.00137577 per success. Against that separate fixture's per-success estimate, the E029/E030 token-priced API equivalent is 89.4% lower per Luna rubric pass and 88.9% lower per completed answer. This is a promising model-spend estimate, not evidence that Orbit costs less for equivalent desktop work: Freefall and the Luna pilots use different task sets, prompts, UI fixtures, completion protocols, and sources for estimated spend.

No whole-route electricity or actual bill was observed. Capture, review, local runtime, retries, taxes, and hardware are not priced here. Do not convert ChatGPT credits to USD without an account-specific purchase rate. Keep this result separate from the blocked direct-API attempt: E058's metadata GET returned HTTP 401, and this reprice does not claim to unblock Luna API billing.

## Reproduction

```powershell
python experiments/rustfall/experiment-059-2026-12-21-luna-token-cost-normalization/audit_costs.py
```

The command rereads the 24 E029/E030 `receipt.jsonl` files and paired analyses, verifies every receipt is one real `gpt-6-luna` dispatch, recalculates the totals, and writes cost-analysis.json (`cost-analysis.json`). Rate inputs are recorded with links to the [OpenAI API pricing page](https://developers.openai.com/api/docs/pricing) and [ChatGPT rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business). The Freefall baseline is linked to the inspected commit in the JSON report.