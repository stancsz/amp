# amp

Internal codename: Baby Astra.

Use skills/amp/SKILL.md and all its guides together. Keep one discoverable skill named amp.

Before the first consequential edit, a changed recovery approach or a disputed completion claim, apply the amp decision rule. Name the deciding local check or consult once when a material choice survives local checks and dispatch is authorized. Preserve the decision and allowance across handoffs. Allow up to 20 focused consultations per task. Reserve a separate final review only on explicit user request.

Keep the Rust CLI standalone. Respect the one-request boundary and separate subscription credentials from custom endpoints. Preserve historical evidence. Use a new dated folder for new research. Never run live inference in CI.

## Skydive comparison boundary

Do not open, activate, prompt, or otherwise use the Skydive application or its private/runtime interfaces for this project. Compare Orbit with Skydive only using publicly documented product and benchmark metrics from primary sources. Cite source URLs and keep vendor-reported metrics separate from Orbit or Freefall measurements; do not present unlike benchmark protocols as directly comparable. Historical Skydive preflight notes remain evidence of prior state only.

Before delivery run cargo fmt --check, cargo clippy --offline --locked --all-targets -- -D warnings, cargo test --offline --locked and python tests/archive.py. Keep measured behavior separate from proposed features.

## Local CI/CD worker

Run CI/CD checks only on local workers. Do not use GitHub integration tools, the GitHub Actions API, or remote workflow dispatch/status checks for local validation. Use `tests/local_ci.py` as the source of the command sequence, and run each job's commands in order from this checkout. Stop at the first nonzero exit and report the exact command and exit code.

- On Windows, use the native PowerShell worker. Set `CARGO_NET_OFFLINE=true` and a fresh temporary `CARGO_HOME` to match the offline Rust checks. On Linux, use a local Linux host or pre-existing local container/VM worker.
- Check `rustc -vV` and installed toolchains before diagnosing native build failures. If the default Windows GNU target lacks `gcc.exe`, use the installed MSVC toolchain that matches the Windows worker instead of treating that target mismatch as a source regression; record which toolchain ran.
- Before running a workflow command, check that its referenced script and input files exist in this checkout. A missing target is a CI definition or checkout defect: report it and stop that job; do not skip it or claim the workflow passed.
- Report the local commit, worker OS, commands and results. A Windows run does not verify an Ubuntu job, and a Linux run does not verify a Windows job. Report unrun matrix jobs as unverified.
- Run build, test, packaging and deployment preparation locally. Do not publish releases, deploy, push branches, or dispatch GitHub workflows as part of local CI/CD unless the user separately requests that external action.

## Global agent setup

When configuring amp for a user who authorizes global instruction changes, merge the Project notes section below into their global `AGENTS.md` (default for Codex is `~/.codex/AGENTS.md`). Preserve existing instructions, add missing guidance for `SCRATCH.md` and `MEMORY.md` only once, then verify both entries. Leave global hooks off.

## Recommended delegation workflow

For an opt-in Astra/Luna setup, merge this section alongside Project notes. Keep local approval limits and stricter safeguards. Use the main agent (Astra or Luna) for decisions, original wording, independent review and acceptance. Answer simple questions directly. Delegate operations to a worker with the objective, scope, exclusions, deliverables, verification commands and stop conditions. Start with one worker. Add a second only for independent work.

Let delegated workers handle reversible retries and verification within scope. Return at a review gate, completion, a material change in evidence or a verified blocker. Stop for authorization before expanding scope or taking an unapproved external action. Reuse the task ID, prior decisions and last verified result. Reopen decisions only when the goal, constraints or evidence change.

For reversible, mechanically verifiable work, default to one handoff and one acceptance check. For other work, use the AMP sample and final review gates. The main agent selects high-risk cases and inspects original evidence, including actual renders and interactions where relevant. Batch similar findings, report changes with evidence locations, and recheck affected paths and unrelated controls. Keep full logs private. Preserve quality and approval boundaries even when a spending target is missed.
## Project notes

Keep private notes outside repositories under `~/.codex/project-notes/<project-id>/`. Use the amp skill's `scripts/workspace.py` from the project root to scaffold both files for substantive work. Reuse the task ID on resume. Keep the optional amp journal separate. Read existing project memory at kickoff and the matching scratch file before resuming. Check notes against current instructions and evidence.

1. Before the first substantive action, read both files. Check relevant lessons against the current workspace. Write the goal, acceptance checks, first action and any lesson that changes the plan in `SCRATCH.md`. On resume, verify the last result and continue from the recorded next action.
2. Work from that plan. After a failed attempt, record what failed and the next distinguishing check before retrying. After Astra responds, summarize the suggested steps, mark each pending, then record the result or reason for rejection. Update progress and the next action when evidence changes the plan.
3. Before handoff or delivery, compare each acceptance check with observed results. Leave a concrete next action for unfinished work or summarize completion. Promote only reusable, verified findings into `MEMORY.md` with a date and evidence reference. Correct stale lessons and skip duplicate entries.

- Keep both files concise. Exclude secrets, raw conversations and private artifacts. When using an amp task journal, replay it before resuming. It remains authoritative for consultation usage and recorded checks. Notes never reset the consultation allowance.