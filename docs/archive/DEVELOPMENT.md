# Development evidence after Preview 1

The optional Codex transport was exercised on Windows with file-backed sign-in, low effort and synthetic inputs. One dispatch per row. The first decision used a JSON response prompt and failed validation. After switching to an exact plain label with local validation, the following independent checks completed on gpt-6.3-astra.

| Synthetic check | Observed | Input / output tokens |
|---|---|---:|
| Initial JSON decision | Incomplete, invalid contribution | 145 / 17 |
| Choose A from B, A, C | A | 130 / 33 |
| Correct 2 + 2 = 5 | Two plus two equals four. | 103 / 32 |
| Brief for a test runner | Required one test and rejected an empty run | 107 / 44 |
| PNG digits | 83242 | 206 / 6 |
| WAV speech | Elephant | 134 / 6 |
| PNG + WAV | 83242 elephant | 253 / 7 |
| Synthetic Rust constant | 7129 | 108 / 19 |

These are integration observations on development builds, not a controlled capability comparison. Output counts include reasoning. No provider bill was verified. The pilot assets are familiar synthetic fixtures. Real-world media fidelity and held-out skill transfer remain open.

The [paired scorer](../../experiments/README.md) reproduces four delayed hints using 2,294 Astra tokens. Compared with a second retry it recovers case 2. Compared with retrospective local correction it recovers no extra cases. The resulting starter policy checks completion, local syntax and negative controls first. It does not select tasks automatically.
