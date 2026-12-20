# Unfamiliar task amplification experiment

## Question

Does one task-specific Astra hint help a 4B open-weight model solve genuinely unfamiliar tasks? How much does it help beyond giving the same 4B model another local pass, and how much of Astra's direct performance gap does it close?

The model is Gemma 4 E4B. It had the strongest direct first-pass score of the three 4B models in the separate V1 weakness suite (51/100); that is the selection rationale, not evidence that it is best on every task. V1 remains unchanged at `../2026-12-20-4b-weakness-amplification/`.

## Frozen task set

The final task file is `tasks.jsonl`, SHA-256 `133646ec9d6fb3dc95dc680645fb9dfa782f605132b57fa067ee515965a4dbfd`. It contains 60 unfamiliar tasks, ten each in six categories, plus 20 familiar controls. The unfamiliar cases define new rules, APIs, incidents, or document relations in the prompt and use task-specific data and hidden expected outputs. The six categories are invented specs, root-cause debugging, unfamiliar document synthesis, planning, novel-rule transfer, and design judgment. The familiar controls are simple arithmetic/lookup cases.

Five cases are excluded from final scoring because pilot dispatches exposed them: `novel/routing-00`, `novel/routing-11`, `novel/routing-12`, `novel/routing-13`, and `novel/debug-01`. The generator retains them so the complete frozen history and every intermediate suite hash remain visible. Pilot outputs are in `runs/`; they do not enter `runs/paired.jsonl`.

Models see only each task's prompt. Expected objects and root-cause leakage terms remain local to the runner. The grader compares parsed JSON objects exactly. Preparation checks verify every gold answer passes and `{}` fails. The task families use a finite set of formats, so results establish transfer to fresh instances of these six unfamiliar task families, not broad generalization to every new real-world workflow.

## Paired arms

Every scored task is run in all four arms. Arm order is deterministically shuffled per task. The runner checkpoints after each model request and retains incomplete provider results.

1. **4B direct:** one `amp run --provider ollama` request.
2. **4B extra local:** one direct request followed by an independent critique-and-revision request to the same Gemma model.
3. **Astra hint + 4B:** one Astra hint request through the Codex provider, then one Gemma answer request. Hint instructions forbid final values, IDs, JSON answers, code, and worked calculations; the scorer audits hints for expected answers and task-specific answer phrases. A leaked hint counts as a failed assisted case.
4. **Astra direct:** one Astra request through the Codex provider, using the same task prompt and exact JSON grader.

The pre-run Amp method review identified answer leakage as a false source of apparent transfer. Hints therefore cannot contain final values, IDs, answer JSON, code, or worked calculations, and the runner checks them against task-specific expected values and answer phrases.

All local outputs require a single real dispatch, the exact served Gemma tag, a live `/api/ps` context of 8192, and the expected model digest prefix. Astra outputs require a single real dispatch from `gpt-6.3-astra`. Abstentions, errors, invalid JSON, and route mismatches score as failures. No task is retried after an Astra once-marker has been created.

## Measures

The primary comparison is paired exact-pass accuracy on unfamiliar tasks, with the 20 familiar controls reported separately. The analysis reports pass-rate differences, paired wins/losses/ties, and a deterministic paired bootstrap 95% interval. It compares Astra-hint against direct Gemma, Astra-hint against the extra-local arm, and direct Astra against direct Gemma. Frontier gap closed is `(hint accuracy - direct 4B accuracy) / (Astra accuracy - direct 4B accuracy)` when the denominator is positive. Astra tokens and elapsed time are divided by additional accepted tasks when that gain is positive. Model tokens are not converted to dollars because the receipt does not confirm a billable price.

Precommitted success threshold: at least a 15 percentage-point improvement over direct Gemma on unfamiliar tasks, a paired 95% interval above zero, and a positive advantage over the extra-local arm. This is a threshold for a large practical effect in this suite, not a universal model claim.

## Reproduction

Preparation and objective grader controls:

```powershell
python benchmark.py prepare
python benchmark.py check
```

The tested feature-enabled Amp binary is built into an isolated target directory. Run Cargo from outside the repository so the incomplete project vendor override is not selected:

```powershell
cargo +1.95-x86_64-pc-windows-msvc build --manifest-path C:\Users\stanc\github\baby-astra\Cargo.toml --offline --locked --features ollama,codex --target-dir C:\Users\stanc\github\baby-astra\target\amp-unseen-v2
```

Full live run:

```powershell
python benchmark.py run --output paired --amp-path C:\Users\stanc\github\baby-astra\target\amp-unseen-v2\debug\amp.exe --exclude novel/routing-00,novel/routing-11,novel/routing-12,novel/routing-13,novel/debug-01
python benchmark.py score
```

Live inference is intentionally outside CI. The harness records actual Amp receipts and live model context for every local request.

## Results

The complete paired run scored 80 tasks: 60 unfamiliar and 20 controls. All 480 model requests completed with exactly one dispatch. Every local request reported Gemma 4 E4B, the expected model digest, and live context 8192. The hint audit found no output value, choice ID, or task-specific answer phrase in Astra's hints.

| Group | Gemma direct | Extra local pass | Astra hint + Gemma | Astra direct |
|---|---:|---:|---:|---:|
| Unfamiliar | 28/60 (46.7%) | 21/60 (35.0%) | 35/60 (58.3%) | 59/60 (98.3%) |
| Familiar controls | 7/20 (35.0%) | 10/20 (50.0%) | 9/20 (45.0%) | 20/20 (100%) |
| All tasks | 35/80 (43.8%) | 31/80 (38.8%) | 44/80 (55.0%) | 79/80 (98.8%) |

On unfamiliar tasks, Astra hints added 7 net passes over Gemma direct: **+11.7 percentage points**, with paired 95% bootstrap interval **+5.0 to +20.0 points** (7 wins, 0 losses, 53 ties). The hint arm also beat the extra local pass by **23.3 points** (15 wins, 1 loss, 44 ties; interval +11.7 to +35.0). The precommitted “massive” threshold was +15 points, a positive paired interval, and an advantage over extra local compute. The point estimate missed the +15 threshold, so this run does not meet the precommitted massive-gain criterion.

Direct Astra beat direct Gemma by 31/60 tasks on the unfamiliar set, a **51.7 point frontier gap**. The Astra hint arm closed **22.6%** of that gap. Gemma's assisted accuracy reached 58.3%, while direct Astra reached 98.3%. This is a meaningful but limited improvement, not parity with Astra.

The gains concentrate in some task families. Astra hints scored 6/10 on planning versus Gemma direct's 2/10, 9/10 on root cause versus 8/10, and 4/10 on unfamiliar document synthesis versus 3/10. They did not help on the novel-rule transfer slice: Gemma scored 0/10 both directly and with a hint, while Astra direct scored 10/10. On invented specs both Gemma arms scored 6/10, while Astra direct scored 10/10. The design-judgment hint result was 10/10 versus 9/10 direct Gemma, but the extra-local revision arm fell to 4/10.

The 20 familiar controls are too few for a firm comparison. Astra hints were +10 points over direct Gemma, but their paired interval ranged from -15 to +35 points. This small set should not be treated as a stable estimate for familiar tasks.

The 80 Astra hint calls used 24,525 input-plus-output tokens and 189.3 seconds of reported model time. Their net gain was nine accepted tasks across all groups, or about **2,725 Astra tokens and 21.0 Astra seconds per additional accepted task**. Direct Astra used 21,493 tokens and 161.7 seconds for 44 more accepted tasks than direct Gemma. Subscription receipts did not provide a billable dollar amount.

## Conditional recovery follow-up

After the first trial, the harness allowed retries **only on first-pass failures**. Each retry received the same generic “verifier rejected” feedback without the expected answer. The local arm received up to three Gemma retries. The assisted arm received up to three Astra hint→Gemma retries. The hidden exact grader checked every output; each arm stopped on its first accepted answer. This reuses the frozen V2 cases and measures recovery policy, not a new holdout.

| After up to three retries | Passes | Score | Recovered among 45 initial failures |
|---|---:|---:|---:|
| First-pass Gemma baseline | 35/80 | 43.8% | — |
| Gemma-only retries | 46/80 | 57.5% | 11/45 (24.4%) |
| Astra hint + Gemma retries | 53/80 | 66.3% | 18/45 (40.0%) |

On the 60 unfamiliar cases, Gemma-only retries reached 36/60 (60.0%) and Astra-assisted retries reached 41/60 (68.3%), from 28/60 (46.7%) initially. The assisted path recovered 13 of 32 unfamiliar failures (40.6%); local-only retries recovered 8/32 (25.0%). On the 20 controls, the final scores were 12/20 assisted and 10/20 local, from 7/20 initially.

The three local retries recovered 10 cases on attempt 1, one on attempt 2, and none on attempt 3. The Astra-assisted retries recovered 8, then 5, then 5. Across all 80 tasks, Astra-assisted final accuracy beat the first-pass baseline by 22.5 points (paired 95% bootstrap interval +13.75 to +32.5). Local retries gained 13.75 points (interval +6.25 to +21.25). The assisted arm beat local retries by 8.75 points, but its paired interval ranged from 0 to +18.75 (11 wins, 4 losses, 65 ties), so this run does not establish a clear head-to-head winner between the two three-retry policies.

After the final evidence review, failure-only paired outcomes were stratified by whether the assisted route had an interrupted or uncertain request. Among 34 failures with all assisted requests completed, there were 10 assisted-only recoveries, no local-only recoveries, six recoveries in both arms, and 18 in neither. Among 11 failures with an assisted execution anomaly, there was one assisted-only recovery, four local-only recoveries, one recovery in both, and five in neither. This post-run diagnostic suggests interruptions obscured some assisted gains; the subgroup sizes are small and were not a precommitted hypothesis test.

| Unfamiliar category | Baseline | Gemma retries | Astra-assisted retries |
|---|---:|---:|---:|
| Invented specs | 6/10 | 6/10 | 9/10 |
| Root cause | 8/10 | 10/10 | 10/10 |
| Unfamiliar documents | 3/10 | 3/10 | 8/10 |
| Planning | 2/10 | 7/10 | 4/10 |
| Novel rule transfer | 0/10 | 0/10 | 0/10 |
| Design judgment | 9/10 | 10/10 | 10/10 |

Neither retry policy recovered any of the ten novel-rule transfer tasks. Astra hints helped most on unfamiliar document synthesis, while Gemma-only retry helped more on planning. The task category matters more than the aggregate suggests.

The experiment performed 114 local-only retry calls, 114 Astra hint attempts, and 113 assisted Gemma answer calls. Twenty-two assisted Gemma calls ended `incomplete/interrupted` and count as failed trials. One Astra response became uncertain after a Windows text-decoding error; its existing once marker prevented a retry, so it also counts as a failed trial. The hint audit found zero answer leaks. The 114 hint attempts used 40,950 tokens and 272.2 seconds of reported Astra time, or about **2,275 Astra tokens and 15.1 seconds per recovered task** (18 extra passes over baseline). The three local retries used 39,574 tokens for 11 recoveries. The incomplete run caused by the default-feature binary is preserved separately and is excluded from scoring.

The retry records and verifier decisions are in `runs/recovery-3-retries.jsonl`; the analysis, including execution-anomaly strata, is in `runs/recovery-3-summary.json`. Reproduce the conditional run with the feature-enabled binary after the frozen-suite check:

```powershell
python retry_harness.py check
python retry_harness.py run --amp-path C:\Users\stanc\github\baby-astra\target\amp-dose-response\debug\amp.exe
python retry_harness.py score
```

## Interpretation and limits

This directly tests Astra on fresh, synthetic, task-specific rules and hidden answers, and includes Astra itself as the frontier arm. It shows the frontier advantage the previous template-heavy suite could not measure. The result is narrow to Gemma 4 E4B at the recorded quantization/runtime and these six task families. The families still use finite prompt/output formats, and the familiar controls are small. The experiment supports a modest average boost from one carefully bounded Astra hint, with a large remaining gap on the novel-rule slice. It does not establish a general improvement for every kind of unseen work.

The paired outcomes and 10,000-resample bootstrap summaries are in `runs/summary.json`. Per-dispatch output, receipts, and live runtime context are in `runs/paired.jsonl`. Partial smoke artifacts remain separate in `runs/pilot.jsonl`, `runs/smoke.jsonl`, `runs/verified-smoke.jsonl`, and `runs/final-smoke.jsonl`; none enters the 80 scored rows.
