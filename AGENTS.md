# amp

Internal codename: Baby Astra.

Use skills/amp/SKILL.md for individual work and skills/amp-swarm/SKILL.md for team coordination. Keep one discoverable entry per skill.

Before the first consequential edit, a changed recovery approach or a disputed completion claim, apply the amp decision rule. Name the deciding local check or consult once when a material choice survives local checks and dispatch is authorized. Preserve the decision and allowance across handoffs. Allow up to 20 focused consultations per task. Reserve a separate final review only on explicit user request.

Keep the Rust CLI standalone. Respect the one-request boundary and separate subscription credentials from custom endpoints. Preserve historical evidence. Use a new dated folder for new research. Never run live inference in CI.

## Skydive comparison boundary

Do not open, activate, prompt, or otherwise use the Skydive application or its private/runtime interfaces for this project. Compare Orbit with Skydive only using publicly documented product and benchmark metrics from primary sources. Cite source URLs and keep vendor-reported metrics separate from Orbit or Freefall measurements; do not present unlike benchmark protocols as directly comparable. Historical Skydive preflight notes remain evidence of prior state only.

Before delivery run cargo fmt --check, cargo clippy --offline --locked --all-targets -- -D warnings, cargo test --offline --locked and python tests/archive.py. Keep measured behavior separate from proposed features.

Run CI/CD only locally with `python tests/local_ci.py` and on Linux also `python tests/local_ci.py --schemas`. Stop on first failure. Keep hosted workflows disabled.

## Codex Amp hooks

The Codex installer enables Amp hooks by default for SessionStart, UserPromptSubmit, SubagentStart, PreToolUse, PostToolUse and Stop. Use `--no-hook` to leave hook settings unchanged. Review trust in Codex. Hooks provide guidance when events are surfaced and do not guarantee compliance. Stop follow-up requires an explicitly approved, private scoped diagnostic. For multi-step work, plan and execute using AMP, retain the task ID, and link each delegated child record to the parent task. Preserve the decision and consultation allowance across handoffs.

## Global agent setup

[setup/AGENTS.md](setup/AGENTS.md) is the canonical shared guidance for authorized global setup. Preserve its headings and dash bullets for agents-md prefix sync. Preserve unrelated instructions, hooks and Codex trust settings. Keep AMP hooks enabled unless the user opts out and the optional delegation and audit profile off.

For Codex, offer `python tools/install.py --setup preview` before changing global files. Apply only selected modules with permission. When project-memory is managed by setup, skip manual insertion of the same guidance. Never apply a profile solely because someone installed the bundle.

When configuring amp for a user who authorizes global instruction changes, merge the Project notes section below into their global `AGENTS.md` (default for Codex is `~/.codex/AGENTS.md`). Preserve existing instructions, add missing guidance for `SCRATCH.md` and `MEMORY.md` only once, then verify both entries. Keep AMP hooks enabled unless the user opts out. Preserve unrelated hooks and Codex trust settings.

## Lead review

The main agent may be Astra or Luna. When Luna leads, follow AMP guidance and the same independent review, delegation and approval rules. Only the main agent may issue verdicts. Delegated workers and AMP advice cannot approve.

## Project notes

Keep private notes under Git-ignored `.amp/private-notes/<project-id>/` by default. Set `AMP_NOTES_DIR` to select another base. Use the amp skill's `scripts/workspace.py` from the project root to scaffold both files for substantive work. Reuse the task ID on resume. Keep the optional amp journal separate. Read existing project memory at kickoff and the matching scratch file before resuming. Check notes against current instructions and evidence.

1. Before the first substantive action, read both files. Check relevant lessons against the current workspace. Write the goal, acceptance checks, first action and any lesson that changes the plan in `SCRATCH.md`. On resume, verify the last result and continue from the recorded next action.
2. Work from that plan. After a failed attempt, record what failed and the next distinguishing check before retrying. After Astra responds, summarize the suggested steps, mark each pending, then record the result or reason for rejection. Update progress and the next action when evidence changes the plan.
3. Before handoff or delivery, compare each acceptance check with observed results. Leave a concrete next action for unfinished work or summarize completion. Promote only reusable, verified findings into `MEMORY.md` with a date and evidence reference. Correct stale lessons and skip duplicate entries.

- Keep both files concise. Exclude secrets, raw conversations and private artifacts. When using an amp task journal, replay it before resuming. It remains authoritative for consultation usage and recorded checks. Notes never reset the consultation allowance.

## AMP Swarm

Use QA as the role name and AMP Swarm — QA as its thread title. Keep QA independent of implementation.
Scaffolding prepares the roster and ownership. Leave workers idle until a separate run request.

An explicit Swarm run request authorizes launch and resume within the current
scope and grant without repeated approval. Use the Rust CLI and the Swarm
guide for ownership, dispatch, receipts and recovery. Respect user stops,
expiry, budget and host permissions. Ask before expanding authority.
