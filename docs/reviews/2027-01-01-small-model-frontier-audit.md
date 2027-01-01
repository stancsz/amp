# Small-Model to Frontier (Astra) Design Gap Audit

2027-01-01 · Architecture & design audit · No new model runs or code changes

## Executive Diagnosis

The repository has built a strong **governance, receipt, and audit layer** (one-shot billing isolation, SHA-256 review fingerprints, replayable task journals, and offline contract validation), **not yet a cognitive/execution amplifier** capable of lifting a small model (4B local or mid-tier like Luna) to frontier Astra behavior.

**Core interpretation:** AMP currently assumes the executing agent is already smart enough to orchestrate AMP. Every mechanism in the project's own experiments that actually moved small models toward Astra—constrained operation locking, deterministic tool/state scaffolding, executable verifier-backed retry loops, and Astra-authored structured tool plans—lives only in isolated research harnesses, while production AMP delivers prose Markdown skills, manual CLI ceremonies, and plain-text advice.

## Scope and Limitations

- **Method:** Static inspection of documentation (`README.md`, `docs/NORTH_STAR.md`, `docs/RESEARCH.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/reference/*`, `docs/archive/*`), research summaries (`docs/research/*`), Rust CLI sources (`src/main.rs`, `src/advice.rs`, `src/contract.rs`, `src/context.rs`, `src/config.rs`, `src/ollama.rs`, `src/settings.rs`, `src/task.rs`, `src/execution/*`), and skill scripts/guides (`skills/amp/*`, `skills/amp-swarm/*`).
- **Not performed:** No live model inference, no execution of `tests/local_ci.py`, no inspection of `src/antigravity.rs` beyond verifying unintegrated research notes, and no audit of private/external runtime state outside the repository.
- **Evidence boundary:** Empirical claims below reuse published repo studies as written; their sample sizes, synthetic formats, and exclusions remain as documented in each linked study.

## Empirical Observations

| Study | Small Model + Mechanism | Observed Result | Frontier Reference |
| --- | --- | --- | --- |
| [4B Weakness](../research/2026-12-20-4b-weakness-amplification/README.md) | 4B models + AMP policy prompt + 1 repair | **45.7%** (137/300) — *worse* than Direct **49.0%** (147/300); 2.7–4.0% on multi-step math, 26.7% on long joins | — |
| [4B Unseen Amplification](../research/2026-12-20-4b-unseen-amplification/README.md) | Gemma 4 E4B + 1 verbal Astra hint | **58.3%** (35/60), closing **22.6%** of the frontier gap; **0/10** on novel-rule transfer; used **more** Astra tokens (24,525) than direct Astra (21,493) | Astra direct: **98.3%** (59/60) |
| [4B Agent v3](../research/2026-12-21-4b-agent-v3/README.md) | Gemma 4 E4B + **Astra executable tool plans** + local harness (conditional on failure) | **99.4%** (179/180), including **30/30** on novel rules; 90/180 tasks used 0 Astra calls (vs. verbal hints 75.0%, Gemma tool agent 56.7%) | Astra direct: **100.0%** (180/180) |
| [Ownership 64](../research/2026-12-20-ownership64/FINDINGS.md) | Luna + Astra direction split | Full Astra direction scored **1/8** joint pass; returning test design to Luna jumped to **4/8** | Astra alone: **8/8** upstream, **1/8** joint |
| [ARC Dory 4B](../research/2026-12-31-arc-dory-4b/README.md) & [Lock-Five](../research/2026-12-31-arc-dory-lock-five/README.md) | Dory 4B + AMP excerpts / op-locking on SWE-bench | **0/5** and **0/3** resolved; AMP added +13.2% prompt tokens and *more* errors (50 vs. 28); locking eliminated op mismatches (12/33 → 0/30) but produced **0 edits** | — |
| [AMP QA](../research/2026-12-31-amp-qa/README.md) | Current production AMP | **0 live paired trials** completed on unseen real tasks; offline fixtures only | — |

## Seven Structural Design Gaps

### 1. Missing Middle Layer: No Production Runtime Controller for Small Models

- **Observation:** [ARCHITECTURE.md](../reference/ARCHITECTURE.md) keeps the Rust CLI stateless and single-request, delegating all execution, state tracking, and tool control to the host agent. Meanwhile, [execution.py](../../skills/amp/scripts/execution.py) is an unattached Python embedding prototype—not wired into any real agent loop.
- **Interpretation (why it blocks Astra-level behavior):** Frontier models hold an internal working memory, recover from bad tool arguments, and transition cleanly from reading to editing. Small models do not—Dory 4B looped on `list`/`read`/`search` for 68 calls without making a single edit ([Lock-Five](../research/2026-12-31-arc-dory-lock-five/README.md)) and repeatedly tried to read directories as files.
- **Missing design piece:** A deterministic **Small-Model Execution Harness** (sitting *above* the one-request `amp` CLI so the CLI boundary stays intact) that owns:
  1. **Constrained decoding / typed tool schemas** (operation locking + strict argument schemas enforced at generation time, not just rejected after the fact).
  2. **Structured working memory** (verified file paths, observed symbols, failed hypotheses, active diff state) injected compactly instead of raw growing transcripts.
  3. **Phase-transition control** (e.g., after *N* read/search steps or repeated errors, force an explicit root-cause hypothesis and targeted edit/probe instead of allowing infinite exploration).
  4. **Deterministic offload** (calculator, table joins, AST/grep indexing, diff application) so 4B models never do arithmetic or multi-table joins in weights.

### 2. Prose Advice Interface vs. Structured Actionable Transfer

- **Observation:** [contract.rs](../../src/contract.rs#L7-L12) and [advice.rs](../../src/advice.rs#L2-L25) only support four plain-text operations (`decide`, `improve`, `ask`, `prompt`). Structured JSON advice in [consult.py](../../skills/amp/scripts/consult.py#L19-L20) is prompt-requested prose, and [execution.py](../../skills/amp/scripts/execution.py#L126-L145) reduces Astra to a binary `allow`/`hold` gate.
- **Interpretation:** Small models suffer from a severe **advice-to-action translation bottleneck**. In [4B Agent v3](../research/2026-12-21-4b-agent-v3/README.md), verbal Astra hints only reached 75.0%, whereas **Astra-authored structured executable tool plans** jumped Gemma 4B to **99.4%** (and fixed novel-rule transfer from 0/10 to 30/30).
- **Missing design piece:** Typed consultation operations (or v2 payload/output contracts) for:
  - **Executable sub-plans / tool programs** (validated against the host's registered tool schema before local execution).
  - **Discriminating invariants / falsification specs** (what existing behavior could silently break + concrete input/output probe, per [Ownership 64](../research/2026-12-20-ownership64/FINDINGS.md)).
  - **Structured edit / verification specs**, not just prose strings or `allow`/`hold` vetoes.

### 3. The Metacognitive Paradox: Small Models Cannot Self-Trigger or Author Lossless Escalation Packets

- **Observation:** [SKILL.md](../../skills/amp/SKILL.md#L28-L31) and [request.md](../../skills/amp/request.md#L86-L110) rely on the executing model to recognize when a choice is consequential and write the `Objective / Proposed approach / Unresolved question / evidence / constraints` packet. [context.rs](../../src/context.rs#L28-L71) only checks lexical structure and non-duplication—not whether decisive evidence is missing.
- **Interpretation:** Weak models are poorly calibrated: they hallucinate confidence on the wrong path, omit the exact conflicting fact they failed to notice (flagged in [BLINDSPOT.md](../BLINDSPOT.md#L25) and the superseded proposal `docs/archive/2026-12-31-astra-gate.md` from local commit `2cab70e`), and escalate too late or on trivial steps.
- **Missing design piece:** **Harness-owned escalation triggers and auto-assembled evidence packets**—triggering consultation automatically from *observable runtime signals* (verifier failure, repeated tool rejection, edit-without-reproducer, conflicting test/control output, budget/progress stall, or low-agreement self-consistency across *k* small-model samples) and packing raw tool outputs, file diffs, and original user constraints directly from the host without lossy small-model summarization.

### 4. Verification Is Self-Attestation, Not Executable Ground Truth

- **Observation:**
  - [task.rs](../../src/task.rs#L44-L48) accepts caller-asserted strings (`fact: "retry.passes=yes"`). Nothing proves the test actually ran or checks the right invariant.
  - [EXECUTION.md](../reference/EXECUTION.md#L56) explicitly notes `amp verify tests` only parses `cargo`/`unittest` stdout and *"does not execute tests or authenticate logs."*
  - [execution.py](../../skills/amp/scripts/execution.py#L83-L108) (`freeze`/`verify`) requires knowing the exact target file bytes upfront—workable for synthetic benchmarks, unusable for open-ended engineering.
- **Interpretation:** Small models close the frontier gap primarily through **verifier-guided test-time search** (try → fail with real diagnostic → repair or escalate). Without an automated, execution-backed oracle (reproducer test that fails before and passes after, negative control, linter/typechecker, differential check, or runtime DOM/pixel probe), small models produce plausible-looking false completions.
- **Missing design piece:**
  - Host-executed, **non-forgeable verification runners** across languages/domains (not just `cargo`/`unittest` log parsers).
  - A mandatory **red-green-control** workflow enforced by the harness (reproducer fails on base → passes on candidate → negative control fails / unaffected regressions stay green) rather than pre-hashed expected output bytes.

### 5. Broken Economics & Calibration (Unconditional Consultation Can Cost More Than Direct Astra)

- **Observation:** In [4B Unseen Amplification](../research/2026-12-20-4b-unseen-amplification/README.md#L78), asking Astra for a hint on all 80 tasks consumed **24,525 Astra tokens (189.3s)** for 44/80 passes, whereas calling **Astra directly** took **21,493 tokens (161.7s)** for 79/80 passes. Meanwhile, [2026-12-28-agy-light-agent](../research/2026-12-28-agy-light-agent/README.md) showed default CLI calls burn ~21K input tokens vs. ~704 tokens with a stripped agent, but that fix is still unintegrated.
- **Interpretation:** The efficiency target in [RESEARCH.md](../RESEARCH.md) ("95% of Astra quality at ≤10% of Astra tokens") is impossible if Astra is invoked unconditionally or with bloated context.
- **Missing design piece:**
  - **Verifier-gated cascade routing:** Run the cheap small model + cheap local verifier first; invoke Astra *only* on verified failures or high-uncertainty/high-blast-radius checkpoints (the pattern that kept 50% of tasks at zero Astra calls in `4b-agent-v3`).
  - **Local test-time scaling before frontier escalation:** Best-of-*N* sampling, self-consistency voting, or parallel worker candidates filtered by local checks *before* spending a frontier call.
  - **Lightweight frontier packet & stripped CLI profile** integrated into production so each Astra call costs hundreds of tokens, not 20K+.

### 6. Prompt/Instruction Overload Hurts Small Models

- **Observation:** [skills/amp/](../../skills/amp) spans 10 Markdown guides, 11 reference docs, and 22 Python scripts. Even Luna Medium spent 146–219s and 506K–981K total tokens on 3 small tasks ([2026-12-31-luna-performance.md](../archive/2026-12-31-luna-performance.md)), and Dory 4B performed worse with AMP excerpts in context.
- **Interpretation:** Small models have fragile instruction-following capacity (as cited in [4B Weakness](../research/2026-12-20-4b-weakness-amplification/README.md): AgentIF in the low 20s for 4B models). Every ceremony rule (`seq+1` JSON journaling, marker naming, scratch conventions) crowds out task reasoning.
- **Missing design piece:** Move **100% of bookkeeping, journaling, marker management, review hashing, and verification plumbing out of the model's prompt and into the deterministic harness**. The small model should only see the minimal task state, allowed typed actions, and concise diagnostic feedback.

### 7. No Verified Cross-Task Skill/Taste Transfer Yet

- **Observation:**
  - Recovery lessons ([lessons.md](../../skills/amp/references/lessons.md), [consult.py](../../skills/amp/scripts/consult.py#L220-L250)) rely on brittle exact 3-tuple string keys (`operation, symptom, condition`) via external `evo` and have no live generalization evidence yet ([RESEARCH.md](../RESEARCH.md)).
  - Frontier taste/judgment ([ASTRA-PATTERNS.md](../research/2026-12-20-taste-transfer/ASTRA-PATTERNS.md)) has only one independent visual choice in the archive and zero validated transfer to small models.
- **Missing design piece:** Converting repeated Astra interventions into **reusable, executable artifacts** (deterministic checks, tool macros, verified rubrics, or few-shot positive+negative examples retrieved by task/error signature)—and measuring whether Astra consultation rate actually *drops* over time on fresh tasks without regressions.

## Concrete Code-Level Gaps & Drift

1. **No constrained decoding / JSON schema in local Ollama adapter** ([ollama.rs](../../src/ollama.rs#L133-L148)): Sends plain-text prompt instructions without Ollama's `format` JSON-schema field, and hardcodes only 3 model tags (`qwen3.5:4b`, `gemma4:e4b`, `nemotron-3.5-bolt:e4b`)—requiring manual patches to run models like `dory2`.
2. **Thinking-token starvation risk on local small models** ([ollama.rs](../../src/ollama.rs#L41-L54), [ollama.rs](../../src/ollama.rs#L128-L144)): `output_limit` caps `Decide` to `64`/`128` tokens (`num_predict`), while `Medium`/`High` effort enables `"think": "medium"/"high"`. Thinking models can exhaust `num_predict` before producing the final option ID.
3. **Provider & model drift between Rust CLI and Python skill scripts:**
   - [settings.rs](../../src/settings.rs#L111-L114) and [PROVIDERS.md](../reference/PROVIDERS.md#L5) support `antigravity-cli`, but [consult.py](../../skills/amp/scripts/consult.py#L151) rejects it (`provider not in ("codex", "openai-api", "openrouter", "openai-compatible")`).
   - [consult.py](../../skills/amp/scripts/consult.py#L18) and [checkpoint_policy.py](../../skills/amp/scripts/checkpoint_policy.py#L33) hardcode `"gpt-6.3-astra"` as the only valid strong advisor, blocking any other frontier teacher model without editing Python code.
4. **Unintegrated 96.7% token-saving fix** ([2026-12-28-agy-light-agent](../research/2026-12-28-agy-light-agent/README.md#L48)): The stripped custom agent (`excludeDefaultComponents: true`) was not yet wired into `src/antigravity.rs`.
5. **Untested end-to-end production loop:** [AMP QA](../research/2026-12-31-amp-qa/README.md#L38) confirms A/B/C/D live arms still have zero completed runs on the current codebase.

## Priority Roadmap to Close the Gaps

Preserving the Rust CLI invariants (standalone, one-request boundary, isolated credentials):

1. **Build a thin, deterministic Small-Model Runtime Harness above `amp` CLI** — own the agent loop, enforce schema-locked tool calls (`format`/grammar + op-lock), maintain compact verified working memory (known files/symbols/diffs), offload deterministic computation/search, and enforce phase transitions (`explore → hypothesize/reproduce → edit → verify`). Remove all journal/marker ceremony from the small model's prompt.
2. **Promote the `4b-agent-v3` win into a first-class contract** — add a structured **plan / invariant / probe** consultation schema so Astra returns executable step graphs or falsifiable invariants instead of prose advice or binary `allow`/`hold` vetoes.
3. **Switch to verifier-gated cascade escalation** — run small model (+ optional local best-of-*N*) + real executable oracle first; let the *harness* auto-escalate to Astra only on verified failure, stall, or high-impact checkpoint, using host-assembled raw evidence packets (never small-model summaries).
4. **Replace byte-hash `freeze()` with red-green-control oracles** — make the harness verify: (a) reproducer fails on baseline, (b) passes on candidate, (c) untouched controls stay green, with authentic execution output captured by the harness itself.
5. **Fix the immediate code drift & run one real 4-arm paired pilot** — add JSON-schema support + dynamic local model support to `ollama.rs`, align `consult.py` with `antigravity-cli` / configurable frontier teachers, wire the lightweight agent profile into `antigravity.rs`, and run a small real paired benchmark (Small solo vs. Small + Harness-only vs. Small + Harness + conditional Astra vs. Direct Astra) measuring **net solves AND total cost (including Astra + small-model tokens)**.

## Open Questions

1. **Target small-model tier:** Are you primarily optimizing for **4B local open-weight models** (Dory 4B / Gemma 4 E4B / Qwen 4B), or **mid-tier hosted models** (Luna Medium) inside Codex/Antigravity? A 4B local model strictly requires Gap #1 (runtime harness + constrained decoding + tool offload), whereas Luna Medium can already edit/navigate repos and gains more immediately from Gaps #2, #3, and #5.
2. **Ownership of the host runtime:** Are you willing to ship a dedicated **AMP Agent Runtime / Runner** (separating the stateful small-model harness from the stateless one-request `amp` consultation CLI), or must AMP remain purely a skill + CLI invoked by an external host agent like Codex?
3. **Acceptable Astra dependency:** Do you want small models to behave like Astra **with conditional sparing Astra calls** (hybrid cascade: e.g., ≤10% Astra budget), or **completely offline/standalone** via local test-time compute + distilled reusable skills?
