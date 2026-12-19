# Baby Astra caller QA and synthetic dogfood

## Finding and fix

A caller constructed an `ask` request with `payload.question` and `payload.context`. Both keys are outside the v1 contract. The CLI correctly rejected the packet with `invalid_json` (exit 4). Moving the question to `goal`, the context to the top-level `evidence` array, and setting `payload` to `{}` passed validation (exit 0). The general starter now lists all four payload shapes, and `tests/contracts.py` exercises both the corrected UTF-8 input and the rejected variant.

## Offline verification

| Component | Observed check |
|---|---|
| Standalone Rust CLI, default provider, profiles, receipts | Format, default Clippy and tests, black-box contracts, Draft 2020-12 schema validation passed on Windows GNU |
| Optional Codex adapter and stream parser | All-feature Clippy and tests, black-box contracts and starter tests passed on Windows MSVC |
| Seven standalone starter skills | Isolated validation and fake-provider invocation passed for each |
| Media and source attachments | PNG, JPEG, WAV and UTF-8 text preparation, mixed files and rejection controls passed |
| Local video grid | 2-by-2 through 5-by-5 frame order, time window and overwrite protection passed |
| Evaluation and historical evidence | Paired score regression, archive integrity and archived score replays passed |

The initial all-feature GNU build failed because the machine lacked `gcc.exe`. The existing MSVC Rust toolchain and Visual Studio C toolchain built the same feature set successfully. This is a toolchain dependency, not a measured adapter failure.

## Authorized live run

The live run used gpt-6.3-astra at low effort through the optional Codex adapter. All ten independent synthetic cases passed their local acceptance conditions. Each receipt reports one dispatch, and all ten request IDs are distinct. The insufficient-evidence case returned exit 2 with no contribution. No retries were made.

| Case | Verified outcome |
|---|---|
| Decide | Option B, the even integer |
| Decide with reason | Option B, separate v2, with the compatibility reason |
| Improve | Corrected 2 + 2 to 4 |
| Ask | Returned 7193 |
| Prompt | Brief requires at least one executed test and failure on zero, with acceptance cases |
| Insufficient input | Insufficient status with no contribution |
| Image | 83242 |
| Audio | Elephant |
| Combined media | 83242 elephant, in order |
| Text | 83242 |

Receipts report 1,384 input tokens and 352 output tokens. Money and subscription-unit charges remain unknown. See [live.jsonl](live.jsonl) for the complete synthetic requests and responses, and [qa.py](qa.py) for the explicit live runner. It requires `--live`, a feature-enabled binary and a new output path. It is never invoked by CI.

## Installed caller dogfood

The installed CLI also passed the contract/schema and starter suites. With a deliberately empty `CODEX_HOME`, it rejected an otherwise valid Codex request before dispatch with `codex_login_required`. The installed product starter's own synthetic example then validated and completed through the signed-in CLI in one independent live request. Its correction preserves the plain-label default and makes JSON opt-in. Locally, `babyastra decide 'Choose' --options A,B --provider fake` returned `A`, and adding `--json` returned the structured selection with option ID `A`. Both caller formats agreed with the correction. The [installed receipt](installed.jsonl) reports a further 126 input and 33 output tokens.

These checks establish the exercised CLI and transport behavior on the synthetic cases. They leave the research questions in the [roadmap](../../ROADMAP.md) open, including natural media fidelity and controlled skill transfer and downstream benefit. The local video helper was exercised with a synthetic video, and the audio and image live inputs are synthetic fixtures.
