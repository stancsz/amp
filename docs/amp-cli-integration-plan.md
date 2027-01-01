# Rust CLI integration in AMP and AMP Swarm

Require AMP and AMP Swarm to use the local Rust CLI for every substantive task. Keep simple conversations lightweight and model calls selective.

## In scope

- Compare the [README](../README.md) and [architecture](reference/ARCHITECTURE.md) with the installed and repository versions of both skills.
- Trace a solo change and a delegated task. Identify where behavior changed and what current tests prove.
- **Use the root README as the sole documentation index.** Move unique links there, redirect the Chinese README and any other references, then remove docs/README.md. Verify the links.

## Required behavior

| Activity | Local Rust CLI | Additional model calls |
|---|---|---|
| Simple conversation | Optional unless required globally | None |
| Code changes | Required | As needed |
| Critical decisions | Required | Astra |
| Recovery decisions | Required | Astra when consequential |
| Agent delegation | Required | As authorized |
| Completion verification | Required | As needed |

Host model restrictions take precedence. The host keeps control of permissions and worker launches. A local CLI call grants no permission to contact a provider.

**Recover automatically, then pause if recovery fails.** If the CLI is missing, broken or incompatible, locate and verify a compatible binary or repair the installation within existing permissions. Allow the checks and repairs needed to restore Rust. If they fail, pause substantive work, explain the blocker and keep simple conversation available.

**Hooks only warn.** Hooks never deny a tool, block a stop, force a retry or grant permission. The skills own the requirements for task registration, delegation and completion. If CLI recovery fails, the agent pauses substantive work under the skill instructions. The host remains usable.

**Use Rust directly with or without hooks.** Both skills must teach when to act, the inputs to supply, how to interpret results and how to recover. Explain missing hook coverage where relevant. A missing hook alone is no reason to repeat a verified task.

## Accepted implementation and [QA](QA.md)

### 1. Reproduce the gap before changing behavior

Trace a solo edit and a delegated review from the installed skills to the Rust executable. Compare the installed and repository skills. Check the resolved executable, including any wrapper. Use disposable local data.

**Pass when** the trace distinguishes a real task or assignment from a Python declaration, a help call or a version check. Record which paths actually skipped Rust. Label simulations separately from observed host runs.

### 2. Teach AMP the solo workflow

Keep the skill entry short. Bundle runnable examples for starting or resuming a [task](reference/CONTINUITY.md), recording observations and [verifying outcomes](reference/EXECUTION.md). Show how to validate requests locally and use Astra for critical decisions and consequential recovery within existing authorization.

**Pass when** the installed examples work outside the checkout. Resume preserves one task. Missing, failed or stale evidence leaves the outcome pending. A routine edit needs no model request. A local stub confirms at most one request per authorized invocation. Never run live inference in CI.

### 3. Teach AMP Swarm the delegation workflow

Use the [swarm journal](../skills/amp-swarm/journal.md) to link the work to its task. Record intent before an authorized host send, bind the actual worker ID when available, reconcile delivery and check the returned evidence. The host launches workers.

**Pass when** each assignment has one owner and a verifiable result. An interrupted handoff resumes without duplicate launches or sends. A journal entry alone cannot prove delivery.

### 4. Add advisory reminders and safe recovery

**Enable the warning-only Stop hook by default** on supported installs and upgrades that register hooks. Respect explicit opt-outs and keep local installs free of global changes. Preserve the existing scoped research check without enabling research behavior globally. The reminder makes no model calls and never restarts a turn.

Check for missing task, assignment or completion evidence at the end of a substantive turn. Use wording like this.

> This turn ended without verified AMP evidence. Please use the relevant AMP skill, check what already happened and redo only the missing steps.

If the host cannot show a reminder at completion, document that limitation. Never invent a past consultation or record an unobserved result. If a required decision was missed, reassess the result before claiming verification.

**Pass when** a fresh default install and a repeated upgrade register the reminder exactly once. An explicit opt-out stays off. Confirm the host displays the warning for missing evidence and still stops normally. Record who can see it. All tools remain available. Verified runs and simple answers get no spurious reminders. A repeated event does not repeat the warning. With hooks absent, the skills still use Rust directly. A missing or incompatible binary triggers authorized recovery, then an agent pause if recovery fails.

### 5. Align documentation and verify the installed workflows

Check that both installed SKILL.md entries concisely document the Rust CLI workflow, including inputs, result interpretation and recovery. Keep the root README as the sole index. Move unique links, update the Chinese README and other references, remove the docs index and align [architecture](reference/ARCHITECTURE.md), installation and skill guidance. Explain that hooks can remind agents but cannot guarantee compliance.

**Pass when** links resolve and both workflows produce the expected Rust records on fresh install and upgrade with full, partial and absent hook coverage. Check the negative cases from steps 1–4. Report the revision, commands, observed results and unverified environments. Distinguish tests that run examples from evidence that an agent chose the right operation.

## Baseline before implementation

The root diagram connects both skills to Rust. The previous skills leave ordinary use discretionary. Consultation and journal helpers still invoke Rust. The frequency of skipped calls remains unknown. [Current hooks](../skills/README.md) are advisory. The previous default profile omitted worker start and stop events, and some native launches bypass the pre-tool hook.