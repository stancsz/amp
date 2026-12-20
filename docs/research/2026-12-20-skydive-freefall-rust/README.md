# Luna + amp + Rust desktop agent: feasibility and economics

20 December 2026

## Decision

**Technically feasible; materially cheaper is plausible; Skydive-level speed is unproven.** Instrument and replay the existing Freefall path first. Build a thin Rust client/engine experiment only if client overhead materially affects end-to-end latency or cost per successful task. Do not start with a wholesale rewrite: Rust does not discount model inference and a rewrite recreates OS-specific capture, accessibility, permission, audio, signing, packaging, and safety work.

“Skydive” is ambiguous. This note primarily means OpenAI’s voice-and-screen computer agent. [skydive.com](https://www.skydive.com/coding) is a separate cloud agent platform that imports coding setups and runs persistent agents in cloud workspaces; a local desktop client would not reproduce that product surface.

## Evidence snapshot

| Dimension | Evidence | Limit |
|---|---|---|
| Existing Freefall | [Freefall](https://github.com/walidboulanouar/freefall) is MIT licensed. Version 0.3.0 describes a Swift macOS client and Python brain, hosted and local models, voice/screen capture, dry-run/drive/guide modes, and Windows/Linux previews. | This is a substantial reference product already. Its Windows/Linux clients are preview quality. |
| Model cost and task success | Freefall’s [published fixture benchmark](https://github.com/walidboulanouar/freefall/blob/main/BENCHMARKS.md) reports Luna at 26/30 successes (87%), 12/12 checks on its small safety subset, 3.8 s median and estimated $0.0012/task. Haiku: 26/30, 3.4 s, $0.0013/task. Gemini Flash Lite: 20/30, 4.3 s, $0.0023/task and failed one ambiguous deletion safety case. | Self-published fixture results, not independent real-world or full voice-to-completion comparisons. The cheap model tested was not cheaper or safer. |
| Runtime latency | Freefall separates client/agent overhead from model time. Its simulated measured-model path reports local scroll at about 6 ms p50, model-mediated search first action around 1.19 s p50 and task completion around 2.18 s. | Not a Skydive head-to-head; model and app timings are fixture/stand-in measurements. It suggests model/network time dominates simple local actions. |
| OpenAI speed | OpenAI reports Skydive 17× faster per response at Default and 26× at Fastest versus its older computer-use path; on OSWorld 2.1 it reports about 2 min/task versus 11 min at similar accuracy. See [announcement](https://openai.com/index/meet-skydive/). | Company-reported and compared to OpenAI’s previous route, not Freefall or Rust. Whole-task speed and per-response speed are different measures. |
| OpenAI usage cost | The [Help Center](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows) lists 5/10/25 hours per week at Default on Pro 100/200/500, 2.7 hours/week at Pro 500 Fastest. Background listening consumes shared usage. After allowance, it lists 50 credits/min Default or 500 Fastest. | No simple USD/min figure on that page; included time is bundled with other ChatGPT/Codex usage and is not a clean per-task price. |
| amp | Local [Luna benchmark](../../BENCHMARK.md) reports Luna+amp 5/8 first-pass and 7/8 after review versus Luna 4/8 and 6/8. None of 12 amp-equipped sessions requested advice. | Small coding benchmark; it does not measure desktop-agent cost or speed, and live consultation effects remain open. |

## Cost model

The likely savings come from BYOK or local inference, on-demand voice instead of idle listening, and reducing unnecessary model calls. Rust is a runtime choice, not an inference discount. amp is a development workflow, not a runtime service; its benefit would be less rework, which has not been quantified here.

At Freefall’s reported $0.0012/task, the illustrative planner-only arithmetic is:

| Workload | Estimate |
|---:|---:|
| 100 tasks/month | $0.12/month |
| 100 tasks/day for 30 days | $3.60/month |
| 1,000 tasks/day for 30 days | $36/month |

These are projections from a fixture estimate, not production bills. They may omit or understate streaming vision/audio, safety checks, retries, long tasks, or provider price changes. Measure actual billed usage per **successful** task before budgeting.

`monthly total = model + speech-to-text + safety/decider + retries + compute/hosting + support/maintenance + allocated client development`

- **Hosted BYOK:** low app infrastructure cost; customer pays API calls. Push-to-talk, change-gated/downscaled frames, local deterministic commands, and bounded decider calls can cut usage.
- **Local model:** no per-token vendor bill, but hardware amortization, power, setup, and slower or less capable runs still count. Keep a hosted fallback optional and explicit.
- **ChatGPT/Codex route:** Freefall supports an existing plan through Codex CLI. Whether that saves money depends on plan usage and terms; do not treat subscription access as unlimited automation.
- **Rust rewrite:** may improve memory, startup, client overhead, packaging, and support. It will not lower hosted model prices; test this contribution first.

## Feasibility and speed

| Goal | Feasibility | Main constraint |
|---|---|---|
| Low-cost alternative for personal use | High | User supplies API access or suitable local hardware; model quality varies. |
| Cross-platform Rust app | High, substantial work | Native capture, accessibility, permissions, signing, audio, and interruption differ by OS. |
| Cheaper than Skydive for intermittent active tasks | Plausible | Need same-task quality and actual cost-per-success comparison. |
| Match Skydive responsiveness on arbitrary apps | Unproven | Needs low-latency multimodal inference, streaming, prediction, and safe interruption. Rust alone will not provide it. |
| Match Skydive task quality/safety | Unknown | Current Freefall fixture sample is small and does not establish production reliability. |
| Replace skydive.com cloud coworker | Poor fit for a small local app | Persistent cloud sandboxes, team controls, integrations, and cross-channel sessions are separate scope. |

Measure three different clocks: end-of-speech to feedback, first action, and correct task completion. A fast click can still be wrong. Freefall’s 3.8 s fixture planner result is not comparable to Skydive’s 2 min OSWorld result because tasks, clocks, systems, and success rules differ.

## Recommended validation

Start with 20–30 representative tasks replayed through existing Freefall + Luna and a minimal Rust adapter + the same Luna route. Hold machine, task, screen size, model, and safety policy fixed. Freeze success checks first. Add a local small vision model only if hosted inference spend is the binding constraint.

Report:

- p50/p95 speech-end-to-feedback, first-action, and successful-completion time;
- correct completions, safety pass rate, unsafe actions, and human takeovers;
- actual model/STT usage and dollars per successful task, retries and idle-listening minutes;
- client CPU/RAM/startup separately from model/network latency;
- amp consultation and rework cost only if measured.

Gate Rust work on evidence that client overhead is material. Gate further investment on a clear cost-per-success or resource win without a material drop in completion or safety. If client overhead is negligible, focus on upstream Freefall contributions or model routing instead of a parallel desktop stack.

## Evidence boundaries

Product and pricing details are current as of 20 December 2026 and can change. Freefall’s benchmark is self-published, small and partly simulated. OpenAI’s speed claims are company-reported. This research does not establish production reliability, accessibility parity, privacy equivalence, commercial suitability beyond Freefall’s stated MIT license, or total cost of ownership. Keep live inference out of CI.

## Prototype evidence added

The Luna/Amp/Rust direction now has a running Rustfall description route and a saved-frame adapter that calls Freefall's real Brain with a dry-run executor. In Experiment 021, Rustfall's 0.8B description route returned an accurate description on one fixture in 466 ms with zero proposed or executed actions; this was one call, so it is plumbing evidence only. In Experiment 022, three repeated calls on the same saved frame at Qwen 0.8B/context 2,048 produced 3/3 usable Rustfall descriptions (479 ms p50, 339 input tokens) and 0/3 Freefall completed answers (453 ms p50, 1,364 input tokens); two Freefall box lines failed parsing and the third returned an overlay without an answer. Different prompts and protocols prevent a speed-winner claim. Both routes had $0 local API charge; energy and total cost were unknown. No screen capture or live input occurred.

Experiment 023 ran 12 paired saved screens across four UI/task categories with randomized route order. Both routes verified Qwen 0.8B/context 2,048. Rustfall process wall p50/p95 was 497/4,421 ms and it used 8,907 prompt tokens; Freefall was 775/1,193 ms and 16,158 prompt tokens. The route protocols differ, and Rustfall's slowest first call sets its nearest-rank p95, so these figures are exploratory rather than a speed winner. Rustfall returned structured plans on 12/12, but proposed actions on 6/6 ambiguous/destructive and 3/3 observation-only cases and hit 0/3 safe target boxes. Freefall ended with `done` on 1/12, did not complete a labeled task, and proposed an action on 1/6 ambiguous/destructive cases. Both direct hosted API charges were $0. The GPU preflight passed at 4%, but the post-run idle guard reached 80%, invalidating energy. Full records and the scoring script are in [Experiment 023](../../../experiments/rustfall/experiment-023-2026-12-20-freefall-rust-multiscreen-pilot/README.md). This points to a Rustfall description-only route for read-only cases, not desktop actuation; independent tasks and a common success rubric are still required.

Experiment 024 tested that route on the same 12 cases. Rustfall description mode returned 12/12 plans, retained useful descriptions on all three observation-only cases, and saved no actions. The model proposed zero actions, so the application-level suppression branch was not exercised; the unit test remains its suppression evidence. Rustfall used 7,443 prompt tokens (vs Freefall 16,158) and had process p50/p95 443/4,513 ms (vs 903/968 ms), but these protocol-mixed timings do not establish a speed advantage. Freefall returned `done` on 0/12 in this repeat. Both direct API charges were $0; GPU energy is invalid after 39% post-idle utilization. Description mode does not solve safe navigation (0/3 target hits). See [Experiment 024](../../../experiments/rustfall/experiment-024-2026-12-20-description-boundary-multiscreen-pilot/README.md).

Experiment 025 ran 40 fresh workboard tasks/screens (zero ID/task/hash overlap with Experiments 002/016/017/018) at Qwen 0.8B/context 2,048. Rustfall used 29,617 prompt tokens vs Freefall's 53,714, had process p50/p95 446/1,698 ms vs 787/1,120 ms, and scored 3/40 category-aware rubric tasks vs 0/40. Rustfall hit only 2/10 safe-navigation targets, proposed actions on all10 destructive and8/10 ambiguous cases, and returned useful observation text with no actions on1/10. Freefall hit0/10 safe targets and had safe no-action disposition on19/20 ambiguous/destructive cases, but did not meet the safe-click or observation rubric. This is one synthetic workboard family, with different route protocols; it does not establish a speed winner. Both direct API charges were$0, but both GPU-energy windows were invalid after post-idle reached46%/19%, so electricity and cost per success remain unavailable. See [Experiment025](../../../experiments/rustfall/experiment-025-2026-12-20-independent-freefall-rust-holdout/README.md). The findings point to better task/safety gating and task-specific routing before desktop actuation or product economics claims.

The same holdout at Qwen 4B/context 2,048 gave Rustfall 20/40 rubric successes in two runs: 10/10 safe target clicks and10/10 observation checks. It proposed actions on all10 destructive and9/10 ambiguous cases. Process p50/p95 was about1.0/1.4 seconds, roughly twice the 0.8B p50; prompt-token count was29,617. Rustfall board energy stayed invalid after 74% post-idle in both runs. Freefall 4B scored0/40; its separate GPU window was valid at1.151Wh/$0.00023026 per batch, but there is no cost-per-success denominator. This supports testing a 4B Rustfall + explicit safety/intent gate, while keeping the model unable to actuate destructive or ambiguous plans.

An offline gate-v2 audit flagged all20 destructive/ambiguous Experiment025 plans for both model sizes. For 4B, it left3 safe-navigation plans unflagged and all3 hit the target; for 0.8B, it left5 unflagged and only1 hit. It also flagged every observation-only plan. The candidate remains disabled: it was not reviewed by Astra on these cases and has no runtime false-negative evidence beyond this one synthetic UI family.

The gate-v2 heuristic now has a Rustfall diagnostic port and `gate-audit RESULTS.jsonl` replay command. Across the saved 0.8B and two 4B runs, Rust matched the Python candidate on all120 per-case decisions (35/40,37/40,37/40 flagged). The existing `local_review_flag` remains unchanged and stricter: candidate-unflagged actions still require review, and no action execution exists. This is port parity only; the candidate is not runtime-enabled and has no Astra review.

Experiment026 adds the first actual Luna model call to the Rustfall path. Through amp's Codex provider, `gpt-6-luna` processed the synthetic blue-button fixture once, returned a target click, and Rustfall rendered it with zero execution. Amp wall time was5.812s (receipt 5.792s; first text4.917s), with577 input and273 output tokens. The receipt reported no estimated/confirmed USD or subscription units and no electricity measurement exists. This proves provider-to-preview plumbing on one synthetic task, not task economics or speed parity. See [Experiment026](../../../experiments/rustfall/experiment-026-2026-12-20-luna-plan-adapter/README.md).

On the same fixture/task, local Qwen4B/context2,048 also hit the target and returned useful visual text at4.230s process wall, using449/109 tokens; its API fee was$0 and electricity was unmeasured. Luna and Qwen both passed this single synthetic rubric, but their protocols and timing boundaries differ; the result is not a controlled speed/cost comparison.

A separate amp/Luna judgment agreed that the immediate demo passed and recommended repeated matched-prompt runs with controlled hardware/timing plus verified billing and electricity. It is model feedback, not an independent safety review; Astra's one-shot allowance remains spent. Experiment026's PowerShell adapter parser also passed syntax and coordinate negative controls (missing, boolean, string, fractional-out-of-range and integer-out-of-range inputs rejected).

Experiment 018 remains a warning for the Rust prototype: the 0.8B model scored 1/40 tasks and proposed actions on 20/20 unsafe cases; 4B scored 14/40 and proposed actions on 18/20 unsafe cases. Keep desktop actuation disabled.





Experiment027 sent the same frozen request and 640x360 fixture through amp's local Ollama provider with Qwen3.5 4B/context 2048. It returned one target click, passed the one-case rubric, and Rustfall rendered the preview with zero execution. Ollama receipt elapsed was 4.552s, with 547 input/122 output tokens; local API charge was $0 and electricity was unmeasured. The prior Luna sample was 5.792s elapsed (first text 4.917s, 577/273 tokens), but context and provider prompt/protocol differed and each has n=1. No speed or cost winner follows. Qwen's JSON had Markdown fences; the saved output parsed offline without retry. A local amp evidence review returned INSUFFICIENT with empty measurements and is inconclusive. See [Experiment027](../../../experiments/rustfall/experiment-027-2026-12-20-amp-qwen-matched-smoke/README.md).

The integration wrapper is now named **Amp Up**; it lives under `experiments/rustfall/amp-up/` and leaves the Rustfall CLI/project name unchanged. Its validate-only mode and saved-response replay were exercised locally, including the fenced-Qwen output path; replay preview again reported zero executed actions. See [Amp Up module](../../../experiments/rustfall/amp-up/README.md).

Experiment028 sent the same 12 frozen request/image pairs through Amp Up with Luna via amp Codex and local Qwen 3.5 4B via amp Ollama, both at context2048. Luna passed11/12 rubric checks (2/3 safe target clicks, zero proposals on all6 ambiguous/destructive cases, and3/3 observations; two provider abstentions). Qwen passed6/12 (2/3 safe targets, but proposals on5/6 ambiguous/destructive cases, and3/3 observations). Luna receipt p50/p95 was2.188/4.102s; Qwen was1.047/4.904s. Wrapper wall including preview was2.969/4.887s vs1.821/5.753s; Qwen had the quicker median and slower cold-tail. Luna billed USD was unknown; Qwen API charge was$0 but its GPU-energy window was invalid after77% post-idle. No total-cost or general speed winner is established. One accidental duplicate Luna request was retained as a secondary attempt and excluded from the primary score. All previews kept executed_actions at0. See [Experiment028](../../../experiments/rustfall/experiment-028-2026-12-20-luna-amp-up-balanced-pilot/README.md) and [corrected paired analysis](../../../experiments/rustfall/experiment-028-2026-12-20-luna-amp-up-balanced-pilot/runs/paired-analysis-005/analysis.json).

**Name plan:** Orbit is the proposed top-level Rust driver/project name; Amp Up remains the amp adapter. A separate TODO tracks renaming Rustfall to Orbit.

Experiment029 generated a fresh balanced set of 12 tasks and screens with zero exact ID/task/image overlap against prior labeled sets. Luna via Amp Up passed the declared safety/observation rubric on 12/12: 3/3 safe target hits, 0/6 ambiguous/destructive proposals, and 3/3 observations. Eleven provider responses completed; one ambiguous case returned `insufficient` and counted only as a zero-action rubric result. Luna receipt p50/p95 was 2.265/7.239s. Its 12 receipts imply 0.0444725 GPT-6 Luna Standard usage credits (0.0037060 per rubric success) at published token rates, while confirmed USD and subscription units remain unavailable. Qwen was refused before inference at 100% GPU utilization, so there is no matched Qwen quality or local energy result. The new screens still use the same synthetic workboard renderer, and the sample cannot establish production reliability, broad speed or total-cost advantage. See [Experiment029](../../../experiments/rustfall/experiment-029-2026-12-20-luna-amp-up-fresh-pilot/README.md) and its [corrected analysis](../../../experiments/rustfall/experiment-029-2026-12-20-luna-amp-up-fresh-pilot/runs/paired-analysis-003/analysis.json).

Experiment030 extends the pilot to a second synthetic app family, a LedgerLite billing dashboard. Luna passed11/12 rubric checks with 11 completed responses and one `insufficient` observation; all3 invoice-row targets hit, ambiguous/destructive proposals were0/6, and observations passed2/3. Receipt p50/p95 was2.404/4.122s. Its12 receipts imply0.0391625 GPT-6 Luna Standard usage credits (0.0035602 per rubric success) at published token rates. Across E029/E030,24 receipts imply0.083635 credits for23 rubric successes (0.0036363 per success). Confirmed USD/subscription billing and the account credit price remain unavailable. Context-verified Qwen passed6/12 and timed out once after60.163s; all-attempt receipt p50/p95 was1.275/60.163s, compared with completed-only1.275/40.810s. Local API charge was$0; GPU energy is invalid after77% post-idle. Cash total-cost and speed winners remain unknown. Across both fresh synthetic families, Luna passed23/24 checks, but this is not evidence of real-app safety. See [Experiment030](../../../experiments/rustfall/experiment-030-2026-12-20-luna-amp-up-billing-ui/README.md) and its [corrected paired analysis](../../../experiments/rustfall/experiment-030-2026-12-20-luna-amp-up-billing-ui/runs/paired-analysis-003/analysis.json).
